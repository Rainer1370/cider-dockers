import logging
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, OrderedDict

from cider.core.constants import BasePathConstants, ComponentType
from cider.core.docker_component import DockerComponent
from cider.core.machine_creator import MachineCreator
from cider.core.medm_io import MedmIO, MedmPrototypes
from cider.core.operate_machine import OperateMachine
from cider.core.utils.result import Result
from cider.core.yaml_parser import MachineInfo, YamlParser
from cider.core.yml_docker_component import YmlDockerComponent

logger = logging.getLogger(__name__)


@dataclass
class EvaluatedMachine:
    """
    Stores information about the current machine being operated on by
    DockerComposeFileManager. Handles comprehensive changes to a machine when
    a component is added or remove.

    This does not handle dependencies.
    """

    machine_creator: MachineCreator
    yaml_parser: YamlParser
    medm_io: MedmIO

    # Fields
    info: MachineInfo = field(init=False)
    evaluated_settings: dict[str, str] = field(init=False)
    component_dict: OrderedDict[str, DockerComponent] = field(init=False)

    def __post_init__(self) -> None:
        self.info = self.yaml_parser.get_machine_info(self.serial_number)
        self.evaluated_settings = self.docker_manager.get_evaluated_environment(
            self.serial_number
        )

        # Create the component dict
        self.component_dict = OrderedDict()
        for name, node in self.info.nodes.items():
            component = DockerComponent(
                node, self.serial_number, self.machine_creator, self.evaluated_settings
            )
            self.component_dict[node.standard_service_name] = component

        self._update_medm_folder()

    @property
    def serial_number(self) -> str:
        return self.machine_creator.serial_number

    @property
    def yml_dict(self) -> dict[str, Any]:
        return self.info.yml_dict

    @property
    def docker_manager(self) -> OperateMachine:
        return self.machine_creator.machine_selector.operate_machine

    @property
    def components(self) -> list[DockerComponent]:
        return [component for component in self.component_dict.values()]

    @property
    def component_names(self) -> list[str]:
        return list(self.component_dict.keys())

    @property
    def nodes(self) -> set[YmlDockerComponent]:
        return set(self.info.nodes.values())

    @property
    def node_names(self) -> set[str]:
        return {node.service_name for node in self.info.nodes.values()}

    @property
    def constants(self) -> BasePathConstants:
        return self.machine_creator.config_io.constants

    def get_component(self, standard_service_name: str) -> DockerComponent | None:
        return self.component_dict.get(standard_service_name)

    def update_component(self, node: YmlDockerComponent) -> None:
        if node.standard_service_name in self.component_dict:
            self.component_dict[node.standard_service_name] = DockerComponent(
                node, self.serial_number, self.machine_creator, self.evaluated_settings
            )

    def add_component(
        self, node: YmlDockerComponent, add_environment_variable: bool
    ) -> YmlDockerComponent:
        """
        Adds a component to the machine.
        :param node: The component to add.
        :param add_environment_variable: Whether to add the component's
            environment variables to the machine's configuration.
        :type node: The node to add.
        :return: The node that was added.
        """
        depends_on_motion_component = any(
            "camera_properties.db" in volume for volume in node.volumes
        )

        # TODO CS-667: Remove when depends_on is removed from all machines.
        components_with_depends_on = {"shadobox", "andor"}
        motion_dependency = None
        if (
            depends_on_motion_component
            and node.standard_service_name in components_with_depends_on
        ):
            motion_dependency = self.get_motion_component_node()
            if motion_dependency is None:
                logger.error(
                    f"{node.standard_service_name} depends on a motion component, "
                    f"but no motion component was found in {self.serial_number}. "
                )
            else:
                motion_dependency = motion_dependency.standard_service_name

        machine_yml_definition = node.get_definition_for_machines(
            dependency=motion_dependency
        ).get(node.standard_service_name)

        machine_node = YmlDockerComponent(
            node.service_name,
            node.compose_file_path,
            machine_yml_definition,
            self.constants,
        )

        node = deepcopy(node)
        node.update(machine_node)

        self.info.nodes[node.standard_service_name] = node
        self.component_dict[node.standard_service_name] = DockerComponent(
            node, self.serial_number, self.machine_creator, self.evaluated_settings
        )

        if add_environment_variable:
            self.add_environment_variable_to_config(node)

        self.save_machine()
        self._add_component_to_medm(node)

        return node

    def add_environment_variable_to_config(
        self, yml_component: YmlDockerComponent
    ) -> None:
        """
        Adds the environment variables that are needed by the component added.
        :param yml_component: The component that was added.
        """
        self._add_port_to_addr_list(yml_component)
        self.machine_creator.save_config()

    def save_machine(self) -> None:
        """
        Save these contents to the machine's docker compose file.
        """
        machine_file = self.info.compose_file
        self.yaml_parser.yaml_reader.dump(
            self.yml_dict, machine_file, default_flow_style=False, sort_keys=False
        )

    def remove_component(
        self, standard_service_name: str, remove_environment_variables: bool
    ) -> None:
        node = self.info.nodes.pop(standard_service_name, None)
        component = self.component_dict.pop(standard_service_name, None)

        if not node or not component:
            logger.debug(
                f"Component {standard_service_name} not found in "
                f"{self.serial_number}. Cannot remove."
            )
            return

        if remove_environment_variables:
            self.remove_environment_variable_from_config(node)

        self.save_machine()
        self._remove_component_from_medm(node)

        logger.info(
            f"Removed component {standard_service_name} " f"from {self.serial_number}"
        )

    def _add_port_to_addr_list(
        self, node: YmlDockerComponent, tab_spacing: int = 4
    ) -> None:
        """
        Add a node's IOC ports to its EPICS_CA_ADDR_LIST variable.
        :param node: The component to add to the port list
        :param tab_spacing: The amount of spaces to indent the port by.
        """
        valid_ports = node.fetch_valid_ports_from_environment()
        self.machine_creator.add_port_to_addr_list(valid_ports, tab_spacing)

    def _add_component_to_medm(self, node: YmlDockerComponent) -> None:
        """
        Add the component to medm.
        :param node: The node to add to medm.
        """
        if not self.has_medm():
            return

        if node.standard_service_name == "medm":
            self._update_medm_folder()

        component_type = self.get_component_type_for_medm(node)
        if component_type:
            self.medm_io.add_component(component_type)

    def has_medm(self) -> bool:
        """
        Check if the machine has a medm component.
        :return: True if the machine has a medm component, False otherwise.
        """
        has_medm = self.get_component("medm")
        if not has_medm:
            logger.debug(f"Medm not found in {self.serial_number}.")
            return False

        return True

    def remove_environment_variable_from_config(
        self, component: YmlDockerComponent
    ) -> None:
        """
        Removes the environment variables that are unique to the component removed.
        :param component: The component that was removed.
        """
        environment_variables = set()
        component_environment_variables = set()

        # Get the environment variables that are unique to the component removed
        for current_component in self.components:
            if component.service_name == current_component.unique_service_name:
                component_environment_variables.update(
                    current_component.environment_variables.keys()
                )
                self._remove_port_from_addr_list(component)
            else:
                environment_variables.update(
                    current_component.environment_variables.keys()
                )

        unique_component_variables = (
            component_environment_variables - environment_variables
        )

        logger.info(
            "Removing containers environment variables " f"{unique_component_variables}"
        )
        for variable in unique_component_variables:
            self.machine_creator.settings.pop(variable, None)

        self.machine_creator.save_config()

    def _remove_component_from_medm(self, node: YmlDockerComponent) -> None:
        """
        Remove the component from medm.
        :param node: The node to remove from medm.
        """
        if not self.has_medm():
            return

        component_type = self.get_component_type_for_medm(node)
        if component_type:
            self.medm_io.remove_component(component_type)

    def get_component_type_for_medm(
        self, yml_component: YmlDockerComponent
    ) -> ComponentType | None:
        """
        Get the component type Enum for this component. Used for adding components
        to medm.
        :param yml_component: Component who's component type we want to get.
        :return: The component type Enum for this component, or None if the component
            does not have a valid component type.
        """
        name = self.get_component_type_name(yml_component)
        if name in ComponentType:
            return ComponentType(name)

        should_ignore_component = self.medm_io.should_ignore_component(name)
        if should_ignore_component:
            logger.debug(
                f"Component {yml_component.standard_service_name} is ignored by medm."
            )
            return None

        # This should never happen, but we'll let the tests fail if it encounters this
        logger.error(f"{name} should have a valid ComponentType, but it does not.")
        return None

    def get_component_type_name(self, node: YmlDockerComponent) -> str:
        """
        Get the name for creating the ComponentType. This will usually
        be its standard service name, but for old dockers, it may be its actual service
        name.
        name. For example:
            - manta-align should be manta-align
            - andor-gen2 should be andor
            - medm-old should be medm

        :param node: Node whose ComponentType name we want
        :return: A possible ComponentType name for the node
        """
        name = node.standard_service_name
        if name not in ComponentType:
            name = node.service_name

        return name

    def _update_medm_folder(self) -> bool:
        """
        Update the medm variation folder after switch machines.
        :return: True if the medm folder was updated successfully, False otherwise.
        """
        medm = self.get_component("medm")
        if not medm:
            logger.error("Component medm not found in current components.")
            return False

        all_adl_folder = None
        for source in medm.run_files:
            if source.name == "all_adl":
                all_adl_folder = source
                break

        if all_adl_folder is None:
            raise ValueError("Could not find all_adl folder in medm bind mounts.")

        medm_folder = all_adl_folder.parent

        # Don't reload if we're still on the same machine, because it
        # will remove components without files from MedmIO
        # This is really only relevant for tests
        if (
            self.medm_io.start_script is not None
            and self.medm_io.start_script.parent == medm_folder
        ):
            return True

        return self.medm_io.load(medm_folder)

    def get_motion_component_node(self) -> YmlDockerComponent | None:
        """
        Get the node associated with the machine's motion component.
        :return: The node of the motion component, or None if no motion component
            is found.
        """
        names = set(self.component_names)
        motion_components = set(
            component_type.value for component_type in MedmPrototypes.MOTION_COMPONENTS
        )
        matching_motion_components = list(names.intersection(motion_components))
        if len(matching_motion_components) == 0:
            return None

        # Default to the first one if it's weird like mfg-01 and uses multiple
        motion_component_name = matching_motion_components[0]
        return self.info.nodes.get(motion_component_name)

    def _remove_port_from_addr_list(self, node: YmlDockerComponent) -> None:
        """
        Removes a node's IOC port from the EPICS_CA_ADDR_LIST environment variable.
        :param node: The component to remove from the port list.
        """
        component_ports = node.fetch_valid_ports_from_environment()
        self.machine_creator.remove_port_from_addr_list(component_ports)

    def export_image(
        self,
        standard_name: str,
        new_tag: str | None = None,
        destination_folder: Path | None = None,
        should_build: bool = True,
    ) -> Result[Path]:
        """
        Export a component's docker image as a tar file.
        :param standard_name: Standard service name for the component we want to export.
        :param new_tag: New tag to add to the image. The exported image will
            use this new tag instead of the original tag.
        :param destination_folder: Folder to save the tar file to. If None, uses
            IOC_DATA.
        :param should_build: Build the docker image in case it doesn't exist yet.
        :return: Result with the path to the tar file. None if the component does not
            exist.
        """
        if should_build:
            self.docker_manager.build(standard_name, self.serial_number)

        node = self.get_component(standard_name)
        if not node:
            return Result.Fail(
                f"{standard_name} is not a component in {self.serial_number}"
            )

        image_parts = node.image.split(":")
        assert len(image_parts) >= 1

        image = node.image
        if new_tag:
            # Add a new tag and export it with the new tag
            image_repo = image_parts[0]
            image = f"{image_repo}:{new_tag}"
            result = self.docker_manager.tag(node.image, image)
            if not result.success:
                return result

        result = self.docker_manager.save(image, standard_name, destination_folder)
        return result
