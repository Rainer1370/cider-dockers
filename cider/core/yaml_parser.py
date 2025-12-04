import logging
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Generator

from cider.core.component_info import ComponentInfo
from cider.core.config_io import ConfigIO
from cider.core.constants import BasePathConstants
from cider.core.yaml_reader import YamlReader
from cider.core.yml_docker_component import YmlDockerComponent

logger = logging.getLogger(__name__)


@dataclass
class MachineInfo:
    """
    A data-class that holds the information about a machine's docker compose file and
    its components.
    """

    compose_file: Path
    nodes: dict[str, YmlDockerComponent]
    extra_items: dict[str, Any] = field(default_factory=dict)

    @property
    def raw_config(self) -> dict[str, Any]:
        base_dictionary = {
            "services": {
                name: component.raw_config for name, component in self.nodes.items()
            }
        }

        if self.extra_items:
            base_dictionary.update(self.extra_items)

        return base_dictionary

    @property
    def yml_dict(self) -> dict[str, Any]:
        component_definitions = {}
        for name, component in self.nodes.items():
            component_definition = component.get_definition_for_machines()
            component_definitions.update(component_definition)

        base_dictionary = {"services": component_definitions}

        if self.extra_items:
            base_dictionary.update(self.extra_items)

        return base_dictionary


class YamlParser:
    """
    Parses a raw docker compose file and produces a formatted dictionary with the
    machine's information in an unevaluated format.
    """

    def __init__(self, config_io: ConfigIO) -> None:
        self.config_io = config_io
        self.yaml_reader = YamlReader()
        self.visited_services: dict[str, dict[str, YmlDockerComponent]] = defaultdict(
            dict
        )

    @property
    def constants(self) -> BasePathConstants:
        return self.config_io.constants

    @staticmethod
    def get_services(raw_config: dict[str, Any]) -> dict[str, Any]:
        services = raw_config.get("services", {})

        return services

    def iter_services(
        self, machine_definition: dict[str, Any]
    ) -> Generator[tuple[str, dict[str, Any]], None, None]:
        services = self.get_services(machine_definition)

        for service_name, service_definition in services.items():
            yield service_name, service_definition

    def get_service_keys(self, raw_config: dict[str, Any]) -> list[str]:
        services = self.get_services(raw_config)
        return list(services.keys())

    @staticmethod
    def get_extensions(service_definition: dict[str, Any]) -> dict[str, Any]:
        extensions = service_definition.get("extends", {})

        return extensions

    @staticmethod
    def evaluate_relative_path_as_absolute(compose_path: Path, path: Path) -> Path:
        compose_path = compose_path.resolve()

        if not path.is_absolute():
            path = (compose_path.parent / path).resolve()

        return path

    def _get_service_config(
        self, service_name: str, raw_config: dict[str, Any]
    ) -> dict[str, Any] | None:
        services = self.get_services(raw_config)
        service_config = services.get(service_name)
        if not service_config:
            standard_service_name = YmlDockerComponent.get_standard_service_name(
                service_name
            )
            service_config = services.get(standard_service_name)

        return service_config

    @staticmethod
    def update_extension(
        new_extension: str | dict[str, Any], compose_file: str | Path
    ) -> dict[str, Any]:
        """
        Updates the extension to be a dictionary if it is a string.
        :param new_extension: The new extension to update.
        :param compose_file: The compose file to update the extension with.
        :return: The updated extension as a dictionary.
        """
        if isinstance(new_extension, str):
            extension_service_name = new_extension
            new_extension = {
                "file": str(compose_file),
                "service": extension_service_name,
            }

        return new_extension

    @staticmethod
    def _make_depends_on_as_dictionary(
        depends_on: str | list[str],
    ) -> dict[str, dict[str, Any]]:
        """
        Makes the depends_on field a dictionary if it is a string.
        :param depends_on: The depends_on field to update.
        :return: The updated depends_on field as a dictionary.
        """
        if isinstance(depends_on, str):
            service_name = depends_on
            depends_on = {
                service_name: {"condition": "service_started", "required": True}
            }
        elif isinstance(depends_on, list):
            depends_on = {
                service_name: {"condition": "service_started", "required": True}
                for service_name in depends_on
            }

        return depends_on

    def update_depends_on(
        self,
        old_depends_on: str | dict[str, dict[str, Any]],
        new_depends_on: str | dict[str, dict[str, Any]],
    ) -> dict[str, dict[str, Any]]:
        """
        Updates the old depends_on field with the new depends_on field and returns a new
        updated field.
        :param old_depends_on: The old depends_on field to add the new depends_on on
         top of.
        :param new_depends_on: The new depends_on field to add to the old depends_on.
        :return: A new dictionary with the updated depends_on field.
        """
        if isinstance(old_depends_on, (str, list)):
            old_depends_on = self._make_depends_on_as_dictionary(old_depends_on)

        if isinstance(new_depends_on, (str, list)):
            new_depends_on = self._make_depends_on_as_dictionary(new_depends_on)

        return {**old_depends_on, **new_depends_on}

    def update_service_definition(
        self,
        old_service_definition: dict[str, Any],
        new_service_definition: dict[str, Any],
        base_compose_path: Path,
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
        :param base_compose_path: The base compose path to use when updating relative
         paths.
        :return: The updated service definition.
        """
        updated_service_definition = old_service_definition.copy()
        for key, value in new_service_definition.items():
            if key == "extends":
                updated_service_definition[key] = self.update_extension(
                    value, base_compose_path
                )
                continue
            elif key == "depends_on":
                updated_service_definition[key] = self.update_depends_on(
                    old_service_definition.get(key, {}), value
                )
                continue

            if isinstance(value, dict):
                if type(old_service_definition.get(key)) != dict:
                    old_service_definition[key] = {}
                updated_dictionary = self.update_service_definition(
                    old_service_definition.get(key, {}), value, base_compose_path
                )
                updated_service_definition[key] = updated_dictionary
            elif isinstance(value, list):
                # Remove duplicates from the new list by checking against the old list
                old_list = old_service_definition.get(key, [])
                unique_items = [item for item in value if item not in old_list]

                updated_service_definition[key] = old_list + unique_items
            else:
                updated_service_definition[key] = str(value)

        # Update the depends_on in case new service doesn't have depends_on field
        depends_on = updated_service_definition.get("depends_on", [])
        if depends_on and not isinstance(depends_on, dict):
            updated_service_definition[
                "depends_on"
            ] = self._make_depends_on_as_dictionary(depends_on)

        return updated_service_definition

    def get_yaml_component(
        self, service_name: str, source: str | Path, get_extensions: bool = True
    ) -> YmlDockerComponent:
        """
        Gets a YmlDockerComponent for a service name from a specific group.
        :param service_name: The services service name as defined in its compose file.
        :param source: Its group name, which is the folder name where its compose
            file is expected to be found, or the path to its compose file.
        :param get_extensions: If true, this will recursively apply its extensions'
            data under this service's definition.
        :return:
        """
        if isinstance(source, str):
            compose_file = self.constants.COMPONENTS_FOLDER / source / "compose.yml"
        else:
            compose_file = source

        if not compose_file.exists():
            raise FileNotFoundError(
                f"Component compose file {compose_file} does not exist."
            )

        component = self.get_service_definition(
            service_name,
            compose_file,
            machine_settings=None,
            get_extensions=get_extensions,
        )
        return component

    def get_component_from_cache(
        self, service_name: str, group_name: str
    ) -> YmlDockerComponent | None:
        """
        Gets a component from the cache if it exists.
        :param service_name: The service name to get the component for.
        :param group_name: The group name to get the component for.
        :return: The component if it exists, otherwise None.
        """
        return self.visited_services.get(service_name, {}).get(group_name, None)

    def handle_machine_extension_from_cache(
        self, extension_name: str, extension_file: Path, is_machine_file: bool = False
    ) -> YmlDockerComponent | None:
        """
        Gets the cached component for an extension using the extension path for the
        group name. Will only return if the component exists in the cache and if the
        extension is from a machine file. If the extension is not from a machine file,
        it returns None.
        :param extension_name: The name of the extension to get the component for.
        :param extension_file: The path to the extension file.
        :param is_machine_file: If True, this indicates that the extension is coming
            from a machine file in which we want to get the component from the cache
            otherwise return None.
        :return: The cached component if it exists and if the extension is from a
            machine file, otherwise None.
        """
        cache_component = None
        if extension_file and is_machine_file:
            group_name = extension_file.parent.name

            cache_component = self.get_component_from_cache(extension_name, group_name)

        return cache_component

    def _create_and_set_component_in_cache(
        self,
        service_name: str,
        base_compose_path: Path,
        service_config: dict[str, Any],
        group_name: str | None = None,
    ) -> YmlDockerComponent:
        """
        Creates a YmlDockerComponent and sets it in the cache for the given service name
        and group name. If the group name is None, it will use the components group
        name.
        :param service_name: The service name to create the component for.
        :param base_compose_path: The base compose path to use for the component.
        :param service_config: The service configuration to use when creating the
            component.
        :param group_name: The group name to use for the component. If None,
            it will use the components group name.
        :return: The created YmlDockerComponent.
        """
        component = YmlDockerComponent(
            service_name, base_compose_path, service_config, self.constants
        )
        self.visited_services[service_name][group_name] = component

        return component

    def get_service_definition(
        self,
        service_name: str,
        base_compose_path: Path,
        raw_definition: dict[str, Any] | None = None,
        machine_settings: dict[str, Any] | None = None,
        get_extensions: bool = True,
        is_machine_file: bool = False,
    ) -> YmlDockerComponent:
        """
        Gets the service definition for a service name. If the service has an extension,
        the extension is applied to the service definition.
        :param service_name: The service name to get the definition for.
        :param base_compose_path: The base compose path to use when updating relative
            paths.
        :param raw_definition: The raw definition to use when getting the service useful
            to avoid extra reads when you already have the definition.
        :param machine_settings: The machine settings to use when evaluating variables.
        :param get_extensions: A flag to determine if the extensions should be applied,
            or only the base service definition should be returned.
        :param is_machine_file: If True, this indicates that the service
            definition is for a machine component, which will use the extension group
            name instead of the base compose path's parent name for checking the cache.
        :return: The service definition for the service name or None if the service
            doesn't exist.
        """
        group_name = base_compose_path.parent.name
        cache_component = self.get_component_from_cache(service_name, group_name)
        if cache_component is not None:
            return cache_component

        if not raw_definition:
            raw_definition = self.yaml_reader.load(base_compose_path)

        service_config = self._get_service_config(service_name, raw_definition)

        extension = service_config.get("extends")
        if extension is None:
            return self._create_and_set_component_in_cache(
                service_name, base_compose_path, service_config, group_name=group_name
            )

        extension_file, extension_name = ComponentInfo.get_extended_service_and_file(
            extension, base_compose_path
        )

        cache_component = self.handle_machine_extension_from_cache(
            extension_name, extension_file, is_machine_file=is_machine_file
        )
        if cache_component is not None:
            return cache_component

        if service_config and get_extensions:
            if not extension_file or extension_file == base_compose_path:
                extension_config = raw_definition
                extension_file = base_compose_path
            else:
                extension_config, extension_file = self.evaluate_extends_dict(
                    base_compose_path, extension_file, machine_settings
                )

            extension_component = self.get_service_definition(
                extension_name,
                extension_file,
                extension_config,
                machine_settings=machine_settings,
            )

            service_config = self.update_service_definition(
                extension_component.raw_config,
                service_config,
                base_compose_path,
            )
            self.add_grandchild_extension_to_config(
                base_compose_path, extension, extension_component, service_config
            )

        return self._create_and_set_component_in_cache(
            service_name, base_compose_path, service_config, group_name=group_name
        )

    def evaluate_extends_dict(
        self,
        compose_path: Path,
        extension_file: Path,
        machine_settings: dict[str, Any] | None,
    ) -> tuple[dict[str, Any], Path]:
        """
        Evaluates any variables in the extends_dict. This is generally done to its
        file key, which may use a variable to allow for dymamic paths.
        :param compose_path: Path the compose file the extends dict was defined in.
        :param extension_file: Path to the service that this extends dict refers to. May
            contain variables that need to be evaluated.
        :param machine_settings: Settings used to evaluate the variables in the
            extension_file path. Generally comes from a machine's settings file.
        :return: A tuple containing extends dict and extension's file path with their
            variables expanded.
        """
        extension_file = Path(
            self.config_io.evaluate_variables(extension_file, machine_settings)
        )
        if not extension_file.is_absolute():
            extension_file = (compose_path.parent / extension_file).resolve()

        extension_config = self.yaml_reader.load(extension_file)
        return extension_config, extension_file

    @staticmethod
    def add_grandchild_extension_to_config(
        compose_file: Path,
        extends_dict,
        extension_component: ComponentInfo,
        service_config: dict[str, Any],
    ) -> None:
        """
        Adds deeper levels of extensions in the service's extends dict.
        For example, if pxm1-gen2-iocs extends pxm1-gen2 which extends pxm1-common,
        pxm1-gen2-iocs's extends dict will look like:
            {
                file: blah
                service: pxm1-gen2
                extends:
                    file: blah
                    service: pxm1-common
            }
        :param compose_file: Path to the root component's compose file.
        :param extends_dict: The root component's extends dictionary from
            its compose file.
        :param extension_component: The component info of the root's extension.
        :param service_config: The root component's compose file as a dict
        """
        if extension_component.extends is None:
            return

        # Avoid overwriting other deeper grandchildren by only doing this
        # if it doesn't have any
        extends_key = "extends"
        has_nested_extends = (
            isinstance(extends_dict, dict) and extends_key in extends_dict
        )
        if not has_nested_extends:
            extends_dict = ComponentInfo.format_extension_config(
                extends_dict, compose_file
            )
            service_config[extends_key] = extends_dict

        extends_dict[extends_key] = extension_component.extends

    def get_machine_info(
        self,
        serial_number: str,
        get_extensions: bool = True,
        machine_settings: dict[str, Any] | None = None,
    ) -> MachineInfo:
        """
        Get the machine information for a specific machine. Assumes its compose files
        follow the standard convention expected by CIDER.
        :param serial_number: Serial number of the machine to get the information for.
        :param get_extensions: If True, the extensions will be applied to the machine
        :param machine_settings: The machine settings to use when evaluating variables.
        :param is_yml_component: If True, the components will be created as
            YmlDockerComponent. Otherwise, it'll be ComponentInfo.
        :return: The machine's information.
        """
        compose_file = self.constants.get_machine_compose_file_path(serial_number)
        machine_info = self.get_compose_file_definition(
            compose_file, get_extensions, machine_settings, is_machine_file=True
        )
        return machine_info

    def get_compose_file_definition(
        self,
        compose_path: Path,
        get_extensions: bool = True,
        machine_settings: dict[str, Any] | None = None,
        is_machine_file: bool = False,
    ) -> MachineInfo:
        """
        Gets the machine definition for a compose file. This is done by iterating
        through the services and updating the service definitions with their extensions.
        :param compose_path: The compose path to get the machine definition for.
        :param get_extensions: A flag to determine if the extensions should be applied,
            or just the base definition.
        :param machine_settings: The machine settings to use when evaluating variables.
        :param is_machine_file: If True, this indicates that the compose file is coming
            from a machine.
        :return: The machine's information.
        """
        raw_config = self.yaml_reader.load(compose_path)
        services = {}
        for service, definition in self.iter_services(raw_config):
            service_definition = self.get_service_definition(
                service,
                compose_path,
                machine_settings=machine_settings,
                get_extensions=get_extensions,
                is_machine_file=is_machine_file,
            )

            if is_machine_file:
                machine_node = YmlDockerComponent(
                    service, compose_path, definition, self.constants
                )
                service_definition = deepcopy(service_definition)
                service_definition.update(machine_node)

            services[service] = service_definition

        extra_items = {
            key: value for key, value in raw_config.items() if key != "services"
        }

        return MachineInfo(compose_path, services, extra_items=extra_items)


def print_dictionary(dictionary: dict[str, Any], indent: int = 0) -> None:
    for key, value in dictionary.items():
        print(" " * indent, key, end=": ")
        if isinstance(value, dict):
            print()
            print_dictionary(value, indent + 2)
        elif isinstance(value, str):
            print(repr(value))
        else:
            print(value)


def main():
    config_io = ConfigIO()
    compose_path = Path(config_io.constants.get_machine_compose_file_path("mx-4127"))
    yaml_parser = YamlParser(config_io)
    machine_definition = yaml_parser.get_compose_file_definition(compose_path)
    logger.info(machine_definition.raw_config)


if __name__ == "__main__":
    main()
