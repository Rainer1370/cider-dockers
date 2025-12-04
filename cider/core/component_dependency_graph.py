import logging
from collections import defaultdict
from pathlib import Path
from typing import Set

import yaml
from networkx import DiGraph, Graph, MultiDiGraph
from pyvis.network import Network

from cider.core.config_io import ConfigIO
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.core.yaml_parser import YamlParser
from cider.core.yml_docker_component import YmlDockerComponent

logger = logging.getLogger(__name__)


class ComponentDependencyGraph:
    """
    Some components depend on others to build. This class defines the dependency graph
    of components (docker services). To account for components that have the same name
    but are in different groups, we also track the possible groups a component may be
    in.

    For example, medm can come from two folders/groups:
        - medm
        - sigray_base
    """

    @staticmethod
    def get_docker_service_names_in_file(compose_file: Path) -> Set[str]:
        with open(compose_file, "r") as file:
            config = yaml.safe_load(file)
            return set(config["services"].keys())

    def __init__(
        self, config_manager: MachineCreator, docker_manager: OperateMachine
    ) -> None:
        self.config_manager = config_manager
        self.docker_manager = docker_manager

        self.visit_all_components()
        self.component_dict = self.build_component_dict()
        self.component_graph = MultiDiGraph()
        self.build_component_graph()

    @property
    def constants(self):
        return self.config_manager.config_io.constants

    @property
    def script_runner(self) -> ScriptAdapter:
        return self.config_manager.script_runner

    @property
    def yaml_parser(self) -> YamlParser:
        return self.docker_manager.yaml_parser

    def visit_all_components(self) -> None:
        """
        Visit all components, creating a dictionary for getting components by their
        service name. Components that share a service name will be grouped into the
        same group key.

        For example, there are two medm services: one in the medm group and one in the
        sigray_base group. It will be stored in the dictionary as:

            "medm": {
                "medm": <YmlDockerComponent>,
                "sigray_base": <YmlDockerComponent>
            }
        """

        # YamlParser stores its own created services, so we should initialize it with
        # all the components
        for compose_file in self.constants.get_all_compose_files():
            _ = self.yaml_parser.get_compose_file_definition(compose_file)

    def build_component_dict(self) -> dict[str, dict[str, YmlDockerComponent]]:
        """
        Build a dictionary of concrete components, where the keys are the service names
        and the values are dictionaries of group names to YmlDockerComponent objects.
        Abstract services are not included.

        :return: A dictionary of components
        """
        component_dict = defaultdict(dict)
        for groups in self.yaml_parser.visited_services.values():
            for node in groups.values():
                assert isinstance(
                    node, YmlDockerComponent
                ), f"Node {node} is not a YmlDockerComponent."

                if node.is_abstract_service():
                    logger.debug(f"Skipping abstract service {node}")
                    continue

                component_dict[node.service_name][node.group_name] = node

        return component_dict

    def build_component_graph(self) -> None:
        """
        Build the graph of components (docker services) with edges pointing to their
        dependencies.
        """
        for component in self.component_dict.values():
            for yml_component in component.values():
                self.add_node(self.component_graph, yml_component)

    def add_node(self, graph: Graph, node: YmlDockerComponent) -> None:
        """
        Add a node and its dependency or extension edges to the graph.
        :param graph: Graph to add the node to
        :param node: Node we want to add
        """
        graph.add_node(node)
        self.add_dependencies_to_graph(graph, node)

    def get_component_node(
        self, service_name: str, group_name: str | None = None
    ) -> YmlDockerComponent | None:
        """
        Get the component node object.
        :param service_name: Service name (unique id) of the component we want to
            retrieve
        :param group_name: Folder name of the component. If None, it's expected the
            component is defined in only one group.
        :return: The component node object
        """
        if service_name not in self.component_dict:
            logger.error(f"{service_name} is not in the dependency graph")
            return None

        group_dict = self.component_dict[service_name]
        if group_name is None:
            group_name = self.get_default_group_name(service_name)

        if group_name not in group_dict:
            logger.error(
                f"{service_name} is not in group {group_name} in the dependency graph"
            )
            return None

        node = group_dict[group_name]
        return node

    def add_dependencies_to_graph(self, graph: Graph, node: YmlDockerComponent) -> None:
        """
        Adds dependencies to the component graph by checking if they exist component
        dictionary and adding their dependencies as edges.
        :param graph: The graph to add the dependencies to.
        :param node: The node to check for dependencies.
        """
        for dependency_name in node.dependencies.copy():
            dependency_node = self.get_component_node(dependency_name)
            assert dependency_node is not None

            dependency_node.is_dependency = True
            graph.add_edge(node, dependency_node, color="red")

    def add_extensions_to_graph(self, graph: Graph, node: YmlDockerComponent) -> None:
        """
        Adds a nodes extensions to the graph as edges. Abstract extensions are skipped.
        :param graph: Graph to add the extensions to.
        :param node: The node to check for extensions.
        """
        for extension in node.extended_services:
            extension_node = self.get_component_node(extension)
            if not extension_node:
                logger.debug(
                    f"Skipping abstract extension {extension} for node {node}."
                )
                continue

            graph.add_edge(extension_node, node, color="blue", dashes=True)

    def get_component_names(self) -> Set[str]:
        """
        Get the service name (unique id) of all components.
        :return: A set of all component service names
        """
        return {component for component in self.component_dict.keys()}

    def get_group_names(self) -> Set[str]:
        """
        Get the group names of all components.
        :return: A set of all component group names
        """
        names = set()
        for group_dict in self.component_dict.values():
            names.update(group_dict.keys())

        return names

    def get_default_group_name(
        self, service_name: str, for_container_name: bool = False
    ) -> str:
        """
        Get the default group name for a component.
            - If it's only part of one group, return that
            - If it's part of multiple groups return the first name we find--with
                some caveats
                - If it's not for container names, returning sigray_base is fine
                - If it is for container names, return the first group name that is
                    not sigray_base

        :param service_name: Unique service name of the component who's default group
            name we want
        :param for_container_name: If True, we want to use this for containers, so use
            the group name that is not sigray_base if it exists
        :return: The default group name that the component belongs to
        """
        groups = self.component_dict[service_name]
        group_names = list(groups.keys())
        default_group = "sigray_base"

        assert len(groups) >= 1
        if len(groups) == 1:
            return group_names[0]
        else:
            logger.debug(
                f"Grabbing the default group for {service_name}, which is in multiple "
                f"groups: {group_names}"
            )

            can_return_any = not for_container_name or (
                default_group not in group_names
            )
            if can_return_any:
                return group_names[0]
            else:
                if group_names[0] == default_group:
                    return group_names[1]
                else:
                    return group_names[0]

        assert False

    def get_dependency_nodes(
        self, component_service_name: str, group_name: str | None = None
    ) -> Set[YmlDockerComponent]:
        """
        Get the nodes that a component depends on to build itself.

        Use this rather than :meth:`_get_dependencies_from_yml` because it contains all
        components, including those with the same name, while the yml method only
        contains the dependencies for the last component with that name.
        :param component_service_name: The service name of the component we want to
            get the dependencies for
        :param group_name: The group name of the component we want to get the
            dependencies for
        :return: The set of dependency nodes
        """
        node = self.get_component_node(component_service_name, group_name)
        dependencies = set()

        for dependency in self.component_graph.successors(node):
            dependency_node = self.get_component_node(dependency.service_name)
            if node.service_name not in dependency_node.extended_services:
                dependencies.add(dependency)

        return dependencies

    def get_dependent_nodes(
        self, graph: DiGraph, service_name: str
    ) -> Set[YmlDockerComponent]:
        """
        Get the nodes that depend on a component.
        :param graph: Graph that contains the node whose dependents we want to find.
        :param service_name: The service name of the component we want to get
            the dependents for
        :return: The set of dependent nodes
        """
        node = self.get_component_node(service_name)
        return {node for node in graph.predecessors(node)}

    def build_visual_graph(self) -> None:
        """
        Builds the dependency graph of the components and saves it to a file and shows
        it via pyvis.
        """
        # Extract edge colors
        net = Network(notebook=False, directed=True)

        # Need to add extensions to a copy; otherwise it messes up how the machine
        # graph gets dependencies or dependents
        graph = self.component_graph.copy()

        # Add nodes and edges to the pyvis network
        for node in graph.nodes:
            net.add_node(str(node), label=str(node))
            self.add_extensions_to_graph(graph, node)

        for source, target, data in graph.edges(data=True):
            net.add_edge(
                str(source),
                str(target),
                color=data.get("color", "black"),
                dashes=data.get("dashes", False),
            )

        net.set_edge_smooth("dynamic")
        net.show("component_graph.html")

    def update_node(
        self, service_name: str, group_name: str
    ) -> YmlDockerComponent | None:
        """
        Update a node in the graph. Generally used when the node's source data
        has changed during runtime, such as after a migration.
        :param service_name: The service name of the node to update
        :param group_name: The group name of the node to update
        :return: The updated node
        """
        node = self.get_component_node(service_name, group_name)
        if not node:
            logger.debug(f"Cannot update {node} because it is not in the graph.")
            return None

        self.remove_node(node)

        new_node = self.yaml_parser.get_yaml_component(service_name, group_name)
        self.component_dict[service_name][group_name] = new_node
        self.add_node(self.component_graph, new_node)

        self.yaml_parser.visited_services[service_name][group_name] = new_node
        return new_node

    def remove_node(self, node: YmlDockerComponent) -> None:
        """
        Remove a node from the graph and service cache. This is generally used when
        updating a node, so that the next time it's added, it will refresh itself
        and look at the compose file for new updates if it has changed.
        :param node: Node to remove from the graph
        """
        self.component_graph.remove_node(node)
        if not node.is_abstract_service():
            del self.component_dict[node.service_name][node.group_name]

        del self.yaml_parser.visited_services[node.service_name][node.group_name]

    def get_all_nodes(self) -> Set[YmlDockerComponent]:
        """
        Get all nodes in the graph.
        :return: A set of all nodes in the graph
        """
        return set(self.component_graph.nodes)


def main() -> None:
    config_io = ConfigIO()

    script_adapter = ScriptAdapter(config_io)
    docker_manager = OperateMachine(script_adapter)
    machine_selector = MachineSelector(docker_manager)
    config_manager = MachineCreator(machine_selector)

    dependency_graph = ComponentDependencyGraph(config_manager, docker_manager)
    dependency_graph.build_visual_graph()


if __name__ == "__main__":
    main()
