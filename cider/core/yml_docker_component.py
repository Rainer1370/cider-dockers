import builtins
import logging
import os
from pathlib import Path
from typing import Any, Dict, Self

from cider.core.component_info import ComponentInfo
from cider.core.constants import BasePathConstants

logger = logging.getLogger(__name__)


class YmlDockerComponent(ComponentInfo):
    """
    Represents a pure yml representation docker service defined in a docker
    compose file.
    Any variables in the data will not be evaluated, since variables are evaluated
    using machine settings.

    This is generally used to parse a compose file or write to a compose file.
    Also stores interfaces for data used by the component dependency graph.
    """

    def __init__(
        self,
        service_name: str,
        compose_file: Path,
        raw_config: dict[str, Any],
        constants: BasePathConstants,
    ) -> None:
        super().__init__(service_name, compose_file, raw_config)

        self.constants = constants

        self.common_compose_file = self._get_common_compose_file()
        self.is_dependency = False

    def __str__(self) -> str:
        return f"{self.service_name} ({self.group_name})"

    def __hash__(self) -> int:
        return hash(str(self))

    @property
    def relative_compose_file_path(self) -> str:
        """
        The relative path of the compose file; this allows us install CIDER in any
        location.
        :return: The compose file path relative to the CIDER root
        """
        try:
            return str(
                self.constants.DEFAULT_COMPOSE_PATH_RELATIVE
                / self.compose_file_path.relative_to(self.constants._cider_root)
            )
        except ValueError:
            # TODO CS-609: Remove this when we figure out how to handle adding machines
            # to the constants fixture during tests without doing this. Not sure if
            # this will cause issues for normal runtime or tests that parse the yml
            logger.error(f"{self.compose_file_path} is not relative to CIDER root.")
            return str(self.compose_file_path)

    @property
    def standard_service_name(self) -> str:
        """
        Gets the standard service name for the docker container. Some names are excluded
        as they have special identifiers like base for sigray-base.
        :return: The standard service name for that service.
        """
        return self.get_standard_service_name(self.service_name)

    @property
    def standard_container_name(self) -> str:
        return self.standard_service_name.replace("-", "_")

    @property
    def extended_services(self) -> set[str]:
        return self.convert_extends_and_depends_on_dict_to_set(self.extends, "extends")

    @property
    def dependencies(self) -> set[str]:
        return self.convert_extends_and_depends_on_dict_to_set(
            self.depends_on, "depends_on"
        )

    @property
    def local_autosave_folders(self) -> set[Path]:
        folders = set()
        for folder in self.volumes:
            local_str_path = folder.split(":")[0]
            local_path = self.constants.convert_string_to_path(local_str_path)
            if "autosave" in local_path.parts:
                folders.add(local_path)

        return folders

    @property
    def local_log_folders(self) -> set[Path]:
        folders = set()
        for folder in self.volumes:
            local_str_path = folder.split(":")[0]
            local_path = self.constants.convert_string_to_path(local_str_path)
            if "iocInfo" in local_path.parts:
                folders.add(local_path)

        return folders

    @classmethod
    def convert_extends_and_depends_on_dict_to_set(
        cls, compose_dict: dict | list | set | str, nested_key: str | None = None
    ) -> set[str]:
        """
        Converts the extends and depends_on dicts from compose.yml to a set of
        service names. This will also grab nested services, such as from extends_on.

        :param compose_dict: The main dict or a nested value that came from reading
            the compose file.
        :param nested_key: If the compose dict has nested services, this is the key
            to look for within it to find those nested services.
        """
        match type(compose_dict):
            case builtins.dict:
                if "service" in compose_dict:
                    set_of_values = {compose_dict["service"]}
                else:
                    set_of_values = set(compose_dict.keys())

                if nested_key in compose_dict:
                    nested_services = cls.convert_extends_and_depends_on_dict_to_set(
                        compose_dict[nested_key], nested_key
                    )
                    set_of_values.update(nested_services)

            case builtins.list:
                # List can't be {values} because it'll convert the string to chars
                set_of_values = set(compose_dict)
            case builtins.set:
                set_of_values = compose_dict
            case builtins.str:
                # Can't use set(values) because it will convert the string to chars
                set_of_values = {compose_dict}
            case _:
                if compose_dict is None:
                    set_of_values = set()
                else:
                    raise TypeError(f"Unexpected type: {type(compose_dict)}")

        return set_of_values

    @staticmethod
    def get_standard_service_name(service_name: str) -> str:
        """
        Gets the standard service name for the docker container. Some names are excluded
        as they have special identifiers like base for sigray-base.
        :param service_name: The service name to be standardized.
        :return: The standardized service name.
        """
        split_name = service_name.split("-")
        if len(split_name) > 1 and split_name[1] in {
            "base",
            "iocs",
            "calibrate",
            "safety",
        }:
            return service_name
        else:
            return service_name.split("-")[0]

    def _get_common_compose_file(self) -> Path:
        """
        Get the docker compose file for the abstract docker service that this docker
        inherits from.

        The common-services.yml file cannot be used to build or run a docker--which is
        why it's not in the same compose file. Instead, it's used to define
        common build and run settings and inherited from to avoid having to redefine
        the same things over and over.
        :return: Path to the common-services.yml file if it exists. If not, returns an
            empty string.
        """
        file_path = self.get_expected_common_compose_file_path()
        if not file_path.exists():
            file_path = Path("")

        return file_path

    def get_expected_common_compose_file_path(self) -> Path:
        file_path = self.compose_file_path.parent / "common-services.yml"
        return file_path

    def is_abstract_service(self) -> bool:
        """
        Check if the component is an abstract service. Abstract services are not fully
        defined services, and so are unable to be built or run. They are used
        purely to define common settings for other services to inherit from.
        :return: True if it's an abstract service, False otherwise.
        """
        expected_common_file = self.get_expected_common_compose_file_path()
        if self.compose_file_path == expected_common_file:
            return True

        return False

    def get_definition_for_machines(
        self,
        dependency: str | None = None,
        simulated_file_location: Path | None = None,
    ) -> Dict[str, Any]:
        """
        Get the docker compose definition for adding a component to a machine.
        It simply inherits from an existing component's service definition.
        :param dependency: The name of a service that this component depends on.
            If provided, it will add a `depends_on` clause to the definition.
        :param simulated_file_location: Used when wanting to update the relative paths
            in the definition to another location.

            E.G.
                Relative Paths points to an extension location from source_location_1,
                but we want to evaluate the relative paths as if they were from
                source_location_2. Which is what this parameter would be.

                This is mainly used for migration.
        :return: The component's docker compose yml definition for the machine
        """
        if simulated_file_location:
            relative_path = os.path.relpath(
                self.compose_file_path, simulated_file_location.parent
            )
        else:
            relative_path = self.relative_compose_file_path

        definition = {
            self.standard_service_name: {
                "container_name": self.standard_container_name,
                "extends": {
                    "file": relative_path,
                    "service": self.service_name,
                },
            }
        }

        if dependency:
            depends_on = self._get_definition_for_requiring_healthy_dependency(
                dependency
            )
            definition[self.standard_service_name].update(depends_on)

        return definition

    @staticmethod
    def _get_definition_for_requiring_healthy_dependency(
        dependency: str,
    ) -> dict[str, Any]:
        """
        Defines a dict that specifies this dependency must be healthy for another
        container to run. Used in machine compose files. Should be appended to another
        docker service's definition.

        This is usually added the motion component as a dependency for detector
        dockers with camera properties, since they need the motion PVs to calculate
        their pixel sizes.
        :return: The depends_on dict
        """
        definition = {"depends_on": {dependency: {"condition": "service_healthy"}}}
        return definition

    def fetch_valid_ports_from_environment(self) -> set[str]:
        """
        Gets valid ioc port names from the given environment. Will only get IOC port
        variables, telnet ports will be ignored.
        :return: A set of environment variables that act as ports.
        """
        ports = self.environment.values()

        valid_ports = set()
        for port in ports:
            if "PORT" in port and "_TL_" not in port:
                valid_ports.add(port)

        return valid_ports

    def _update_volume_list(self, other_list: list[Any]) -> None:
        """
        Updates the volume list with values from another list, avoiding duplicates.
        :param other_list: The other list to merge from.
        """
        for item in other_list:
            if item not in self.volumes:
                self.volumes.append(item)

    @staticmethod
    def valid_field_update(other_field: Any) -> bool:
        """
        Checks if the other field is valid to update this component with. A field is
        valid if it's not None, and if it's a string or collection, it's not empty.
        :param other_field: The other field to check.
        :return: True if the other field is valid, False otherwise.
        """
        if other_field is None:
            return False

        match type(other_field):
            case builtins.str:
                return other_field != ""
            case builtins.list | builtins.set | builtins.dict:
                return len(other_field) > 0
            case _:
                return True

    def update(self, other_component: Self) -> None:
        """
        Updates certain fields of this component with values from another component.
        This is used when merging components from multiple compose files.

        For example, when a machine-specific compose file defines a component that is
        also defined in a common compose file, we want to merge the two definitions.

        :param other_component: The other component to merge from.
        """
        self.container_name = other_component.container_name

        if self.valid_field_update(other_component.tty):
            self.tty = other_component.tty

        self._update_volume_list(other_component.volumes)
