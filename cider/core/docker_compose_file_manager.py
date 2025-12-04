import logging
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Set

from networkx import DiGraph

from cider.core.component_dependency_graph import ComponentDependencyGraph
from cider.core.constants import ComponentType
from cider.core.docker_component import DockerComponent
from cider.core.evaluated_machine import EvaluatedMachine
from cider.core.machine_creator import MachineCreator
from cider.core.medm_io import MedmIO
from cider.core.operate_machine import OperateMachine
from cider.core.select_settings import MachineSelectorProtocol
from cider.core.utils.event import Event
from cider.core.yaml_parser import MachineInfo
from cider.core.yml_docker_component import YmlDockerComponent

logger = logging.getLogger(__name__)


class DockerComposeFileManager:
    """
    Class for handling comprehensive changes needed to add, remove, or update
    components in machines. When adding or removing components, dependencies are also
    accounted for.

    Comprehensive changes include changes to:
    - The machine's compose file
    - The machine's config file

    Note the naming convention:
        - Component: A DockerComponent
        - Node: A YmlDockerComponent, which are the objects stored in the
            dependency graph
    """

    COMPONENTS_WITH_FLY_SCAN_SUPPORT = {ComponentType.APX1, ComponentType.PXM1}
    MOTION_DOCKERS = {ComponentType.PXM1, ComponentType.APX1, ComponentType.XRF1}

    def __init__(self, config_manager: MachineCreator) -> None:
        self.config_manager = config_manager

        self.components_change_started_event = Event()
        self.components_change_finished_event = Event()

        self.dependency_graph = ComponentDependencyGraph(
            config_manager, self.docker_manager
        )
        self.groups_with_only_dependency_components: Set[str] = set()
        self.group_dict = self.create_grouped_component_dict()

        self.medm_io = MedmIO()
        self.machine = EvaluatedMachine(
            config_manager,
            self.dependency_graph.yaml_parser,
            self.medm_io,
        )
        self.machine_graph = self._create_machine_graph()

    @property
    def constants(self):
        return self.config_manager.config_io.constants

    @property
    def machine_selector(self) -> MachineSelectorProtocol:
        return self.config_manager.machine_selector

    @property
    def docker_manager(self) -> OperateMachine:
        return self.machine_selector.operate_machine

    @property
    def _current_components_dict(self) -> dict[str, DockerComponent]:
        return self.machine.component_dict

    @property
    def current_components(self) -> list[DockerComponent]:
        return self.machine.components

    def update_node(self, service_name: str, group_name: str | None = None) -> None:
        """
        Update a yml component in the dependency graph after its source
        data has been modified. Also updates the current components dict
        if the machine is the current machine.

        :param service_name: Name of the docker service we want to update
        :param group_name: Group name of the component to update. If None, this will
            update all nodes with the given service name.
        """
        if not group_name:
            group_names = list(
                self.dependency_graph.component_dict[service_name].keys()
            )
        else:
            group_names = [group_name]

        for group_name in group_names:
            yml_component = self.dependency_graph.update_node(service_name, group_name)
            if not yml_component:
                continue

            self.machine.update_component(yml_component)

    def create_grouped_component_dict(self) -> Dict[str, Dict[str, Set[str]]]:
        """
        Creates a tree that groups components by their group name. Its structure is
        as follows:

            Group Name
                Service Name
                    Set of Dependencies

        :return: The dictionary containing the components grouped by their group name
        """
        groups = defaultdict(dict)
        num_dependencies = defaultdict(int)

        for service_name, group_dict in self.dependency_graph.component_dict.items():
            for group_name in group_dict.keys():
                component = self.dependency_graph.get_component_node(
                    service_name, group_name
                )
                if component.is_dependency:
                    num_dependencies[group_name] += 1

                groups[group_name][service_name] = set()

                # Get dependencies
                dependencies = self.dependency_graph.get_dependency_nodes(
                    service_name, group_name
                )
                for dependency in dependencies:
                    groups[group_name][service_name].add(dependency.service_name)

        # Track groups that only contain dependencies
        for group_name, group_dict in groups.copy().items():
            if num_dependencies[group_name] == len(group_dict):
                self.groups_with_only_dependency_components.add(group_name)

        return groups

    def add_component(
        self,
        service_name: str,
        group_name: str | None = None,
        add_environment_variables: bool = True,
    ) -> None:
        """
        Adds the docker service's yml definition to the machine's docker compose file.
        :param service_name: Name of the docker service in its compose file and the
            component's unique id
        :param add_environment_variables: A boolean to determine whether to add
            environment variables or not. This is useful when you want to retain any
            custom environment variables you have, such as when you are migrating a
            component to another service-base.
        :param group_name: The component's parent folder
        """

        # Create the machine file if it doesn't exist
        machine_file = self.machine.info.compose_file
        machine_file.parent.mkdir(parents=True, exist_ok=True)
        machine_file.touch()

        # Remove any duplicate components
        node = self.dependency_graph.get_component_node(service_name, group_name)
        node_in_machine = self.machine.get_component(node.standard_service_name)
        if node_in_machine:
            self.remove_component(
                node.standard_service_name, remove_environment_variables=False
            )
            add_environment_variables = False

        # Append our component to the machine, overwriting any components
        # with the same service name
        machine_node = self.machine.add_component(node, add_environment_variables)

        for dependency_node in self.dependency_graph.get_dependency_nodes(
            service_name, group_name
        ):
            self.machine.add_component(dependency_node, add_environment_variables)

        self.dependency_graph.add_node(self.machine_graph, machine_node)

    def get_machine_compose_file_path(self) -> Path:
        """
        Get the path to the machine's docker compose file.
        :return: Path to the machine's compose file
        """
        return self.machine.info.compose_file

    def get_depends_on_for_component(self, component: YmlDockerComponent) -> str | None:
        """
        Gets any needed services that the component depends on to be running beforehand.
        This is mainly used because detectors with camera_properties.db will
        depend on their motion docker running first to calculate pixel size.
        :param component: The component to check for depends on components
        :return: The component it depends on or None if it doesn't have one.
        """
        depends_on_motion_component = any(
            "camera_properties.db" in volume for volume in component.volumes
        )
        # TODO CS-667: Remove depends_on from all machines
        components_with_depends_on = {"shadobox", "andor"}
        if (
            depends_on_motion_component
            and component.standard_service_name in components_with_depends_on
        ):
            motion_component_node = self.machine.get_motion_component_node()
        else:
            motion_component_node = None

        return motion_component_node

    def get_component_definition_for_machine(
        self, service_name: str, group_name: str | None = None
    ) -> Dict[str, Any]:
        """
        Get the docker compose definition for adding a component to a machine.
        It simply inherits from an existing component's service definition.

        :param service_name: Name of the docker service in its compose file
        :param group_name: If there are more than one
        :return: The yml definition for adding a component to a machine compose file
        """
        component = self.dependency_graph.get_component_node(service_name, group_name)
        if not component:
            return {}

        motion_component_name = self.get_depends_on_for_component(component)

        definition = component.get_definition_for_machines(motion_component_name)
        return definition

    def get_full_machine_definition(
        self, machine_info: MachineInfo, simulated_file_location: Path | None = None
    ) -> dict[str, Any]:
        """
        Creates a dictionary of components in the given MachineInfo in their
        machine definition format. Including adding any dependencies that the
        components need for the depends_on field.
        :param machine_info: The MachineInfo object containing the machine's
            components and raw config.
        :param simulated_file_location: Used when wanting to update the relative paths
            in the definition to another location.

            E.G.
                Relative Paths points to an extension location from source_location_1,
                but we want to evaluate the relative paths as if they were from
                source_location_2. Which is what this parameter would be.

                This is mainly used for migration.
        :return: The full machine definition dictionary with all components
            in the format for machines.
        """
        machine_definition = machine_info.raw_config

        for component_name, yml_component in machine_info.nodes.items():
            dependency = self.get_depends_on_for_component(yml_component)
            new_machine_definition = yml_component.get_definition_for_machines(
                dependency, simulated_file_location=simulated_file_location
            )

            machine_definition["services"][component_name] = new_machine_definition[
                component_name
            ]

        return machine_definition

    def update_service_definition(
        self,
        old_service_definition: dict[str, Any],
        new_service_definition: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Updates the old service definition with the new service definition and returns a
        new updated definition. This is done by iterating through the items and
        recursively updating nested dictionaries which isn't covered by python's base
        .update() function.
        :param old_service_definition: The old service definition to update with the new
         service definition.
        :param new_service_definition: The new service definition to update the old
         service definition with.
        :return: The updated service definition.
        """
        updated_service_definition = old_service_definition.copy()
        for key, value in new_service_definition.items():
            if isinstance(value, dict):
                updated_dictionary = self.update_service_definition(
                    old_service_definition.get(key, {}), value
                )
                updated_service_definition[key] = updated_dictionary
            elif isinstance(value, list):
                # Convert into a set to overwrite duplicates
                old_list = set(old_service_definition.get(key, []))
                new_list = set(value)
                old_list.update(new_list)

                updated_service_definition[key] = list(old_list)
            else:
                updated_service_definition[key] = value

        return updated_service_definition

    def remove_component(
        self,
        component_service_name: str,
        is_unique_service_name: bool = False,
        remove_environment_variables: bool = True,
        group_name: str | None = None,
    ) -> None:
        """
        Removes a component and its dependencies from the machine. If the dependency is
        shared with another component, it will not be removed.

        :param component_service_name: Name of the component (in the machine file) that
            we want to remove
        :param is_unique_service_name: False if the service name is the standard one
            used for machines. True if it's the unique one used in our graph
        :param remove_environment_variables: A boolean to determine whether to remove
            environment variables or not. This is useful when you want to retain any
            custom environment variables you have, such as when you are migrating a
            component to another service-base.
        :param group_name: The group name of the component to remove or None if nothing
            was given
        """
        try:
            if is_unique_service_name:
                default_node = self.dependency_graph.get_component_node(
                    component_service_name, group_name=group_name
                )
                node = self.machine.info.nodes.get(
                    default_node.standard_service_name, None
                )
            else:
                node = self.machine.info.nodes.get(component_service_name, None)

            if not node or node not in self.machine_graph.nodes:
                info_message = f"Component {component_service_name}"
                if group_name:
                    info_message += f" in group {group_name}"

                info_message += f" not found in {self.machine.serial_number}."

                logger.info(info_message)
                return

            self.machine.remove_component(
                node.standard_service_name, remove_environment_variables
            )

            # Sort in descending order of number of edges for removal
            dependencies = list(self.machine_graph.successors(node))
            dependencies.sort(
                key=lambda x: len(list(self.machine_graph.successors(x))), reverse=True
            )

            # Remove its dependencies
            self.machine_graph.remove_node(node)

            for dependency in dependencies:
                if dependency == self.machine.get_motion_component_node():
                    # TODO CS-667 Remove when detectors don't depend on motion, this
                    #  skips over removing the motion node when removing the detector
                    continue

                # Remove dependencies that are not used by other components, uses
                # predecessors since any component that uses the dependency points
                # at the dependency
                dependents = self.dependency_graph.get_dependent_nodes(
                    self.machine_graph, dependency.service_name
                )
                no_nodes_depend_on_it = dependents == set()

                if no_nodes_depend_on_it:
                    self.machine_graph.remove_node(dependency)
                    self.machine.remove_component(
                        dependency.standard_service_name, remove_environment_variables
                    )

        except FileNotFoundError:
            logger.error(f"Cannot find machine {self.machine.serial_number}.")

    def _create_machine_graph(self) -> DiGraph:
        """
        Create a dependency graph with the components in the machine.
        :return: The machine's dependency graph
        """
        machine_graph = DiGraph()
        for node in self.machine.nodes:
            self.dependency_graph.add_node(machine_graph, node)

        return machine_graph

    def select_machine(self, serial_number: str) -> None:
        """
        Update our current machine and load in its settings.
        :param serial_number: Serial number of the machine we want to select
        """
        self.config_manager.select_machine(serial_number)
        self.machine = EvaluatedMachine(
            self.config_manager,
            self.dependency_graph.yaml_parser,
            self.medm_io,
        )
        self.machine_graph = self._create_machine_graph()

    def add_all_components(self) -> None:
        """
        Adds all components in the dependency graph to the machine's docker
        compose file.
        """
        all_nodes = self.dependency_graph.get_all_nodes()
        for node in all_nodes:
            self.add_component(node.service_name, node.group_name)

    def get_motion_docker_startup_files(
        self, component_filter: list[ComponentType] | None = None
    ) -> set[Path]:
        """
        Gets the motion docker st.cmd files for all the motion dockers in the given
        machine.
        :param component_filter: A list of motion docker types to filter for. If None,
            all motion dockers will be checked.
        :return: The set of st.cmd files for the motion dockers in the current machine.
        """
        if component_filter is None:
            component_filter = self.MOTION_DOCKERS

        found_files = set()

        for motion_docker in component_filter:
            component = self.machine.get_component(motion_docker.value)
            if not component:
                continue

            st_cmd_file = self._get_st_cmd_file(component)
            if st_cmd_file:
                found_files.add(st_cmd_file)

        return found_files

    @staticmethod
    def _get_st_cmd_file(component: DockerComponent) -> Path | None:
        """
        Gets the st.cmd file from the component's bind mounts.
        :param component: The component to get the st.cmd file from.
        :return: The st.cmd file if it exists, None otherwise.
        """
        name = "st.cmd"
        for bind_mount in component.bind_mounts.keys():
            if bind_mount.name == name:
                return bind_mount
        logger.warning(
            f"Could not find st.cmd file for '{component}' in it's bind mounts."
        )
        return None
