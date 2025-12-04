import logging
import os
import shutil
import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, ClassVar

import yaml

from cider.core.config_io import ConfigIO
from cider.core.constants import PathConstants
from cider.core.logger import set_up_logger

logger = logging.getLogger(__name__)


# TODO CS-666: Replace shared attributes with ComponentInfo.
@dataclass
class ComponentCreationData:
    """
    Data related to creating a CIDER component.
    """

    __name: str
    constants: PathConstants
    ioc_boot_path: str

    # Class variables
    PORT_SUFFIX: ClassVar[str] = "_PORT"
    TELNET_PORT_SUFFIX: ClassVar[str] = "_TL_PORT"
    common_container_name: ClassVar[str] = "common-base-container"

    # Sigray base paths
    sigray_base_folder: Path = field(init=False)
    sigray_base_compose_file: Path = field(init=False)
    sigray_base_common_compose_file: Path = field(init=False)
    dockerfile_template: Path = field(init=False)

    # Component paths
    folder: Path = field(init=False)
    dockerfile: Path = field(init=False)
    start_file: Path = field(init=False)
    service_file: Path = field(init=False)
    usb_file: Path = field(init=False)
    common_folder: Path = field(init=False)

    # Others
    image: str = field(init=False)
    ioc_port_name: str = field(init=False)
    telnet_port_name: str = field(init=False)
    start_file_substitutions: dict[str, str] = field(init=False)

    def __post_init__(self) -> None:
        # Sigray base paths
        self.sigray_base_folder = self.constants.COMPONENTS_FOLDER / "sigray_base"
        self.sigray_base_compose_file = self.sigray_base_folder / "compose.yml"
        self.sigray_base_common_compose_file = (
            self.sigray_base_folder / "common-services.yml"
        )
        self.dockerfile_template = self.sigray_base_folder / "Dockerfile.template"
        self.start_file_template = (
            self.sigray_base_folder / "runtime/start_iocs/start_template.sh"
        )

        self.name = self.__name

    @property
    def bind_mounts(self) -> list[str]:
        autosave = (
            self.get_standard_ioc_data_path_string("autosave"),
            f"{self.ioc_boot_path}/autosave",
        )
        logs = (
            self.get_standard_ioc_data_path_string("iocInfo"),
            f"{self.ioc_boot_path}/iocInfo",
        )

        lines = []
        for source_path, docker_path in (autosave, logs):
            line = f"{source_path}:{docker_path}"
            lines.append(line)

        return lines

    def get_standard_ioc_data_path_string(self, folder: str) -> str:
        """:
        Get the standard path to a local IOC_DATA folder.
        :param folder: The name of the folder in IOC_DATA
        :return: The path to the folder in IOC_DATA.
        """
        return f"$IOC_DATA/{self.name}/{folder}"

    @property
    def name(self) -> str:
        return self.__name

    @name.setter
    def name(self, value: str) -> None:
        self.__name = value

        # Component paths
        self.dockerfile = self.sigray_base_folder / f"Dockerfile.{self.name}"
        self.start_file = (
            self.sigray_base_folder / f"runtime/start_iocs/start_{self.name}.sh"
        )
        self.folder = self.constants.COMPONENTS_FOLDER / self.name
        self.service_file = self.folder / "service.sh"
        self.usb_file = self.folder / f"{self.name}.rules"
        self.common_folder = self.folder / "common"

        # Others
        self.image = f"sigray/iocs/{self.name}:$TAG"
        self.ioc_port_name = self.name.upper() + self.PORT_SUFFIX
        self.telnet_port_name = self.name.upper() + self.TELNET_PORT_SUFFIX
        self.start_file_substitutions = {
            "ioc_port_name": self.ioc_port_name,
            "ioc_boot_path": self.ioc_boot_path,
            "ioc_name": self.name,
            "telnet_port_name": self.telnet_port_name,
        }


class ComposeComponentCreator:
    """
    Creates the docker compose definition for a component that builds on the
    sigray_base docker.
    """

    EXTEND_SERVICE = ComponentCreationData.common_container_name
    IOC_CONTEXT = "$CIDER_REPO/iocs"
    NUM_INDENTS_IN_SERVICE = " " * 4
    NUM_INDENTS_IN_SERVICE_START = " " * 2

    def __init__(self, data: ComponentCreationData) -> None:
        self.data = data

    @property
    def extend_file(self) -> str:
        return self.data.constants.convert_path_to_string(
            self.data.sigray_base_common_compose_file
        )

    @property
    def name(self) -> str:
        return self.data.name

    @property
    def command(self) -> list[str]:
        return [
            "bash",
            "-c",
            f"/opt/epics/start_iocs/{self.data.start_file.name}; /bin/bash",
        ]

    @property
    def ports(self) -> list[str]:
        variables = [self.data.ioc_port_name, self.data.telnet_port_name]
        ports = [f"${port}:${port}" for port in variables]
        return ports

    def create_dictionary(self) -> dict[str, Any]:
        """
        Generate the docker compose definition of the component.
        :return: The component's docker compose definition as a dictionary
        """
        yml_dict = {
            self.name: {
                "container_name": self.data.name,
                "image": self.data.image,
                "extends": {
                    "file": self.extend_file,
                    "service": self.EXTEND_SERVICE,
                },
                "build": {
                    "context": self.data.common_folder,
                    "additional_contexts": {"iocs": self.IOC_CONTEXT},
                    "dockerfile": self.data.dockerfile,
                },
                "environment": {
                    self.data.ioc_port_name: "$" + self.data.ioc_port_name,
                    self.data.telnet_port_name: "$" + self.data.telnet_port_name,
                },
                "volumes": self.data.bind_mounts,
                "command": self.command,
            }
        }
        self._replace_paths_with_strings(yml_dict)
        return yml_dict

    def _replace_paths_with_strings(
        self, yml_content: dict[str, Any] | str | list | Path
    ) -> str | list[str] | dict[str, Any]:
        """
        Recursively replace the paths in the yml with strings.
        :param yml_content: Yml content that may contain paths.
        :return: The yml content with paths replaced with strings.
        """
        if isinstance(yml_content, str):
            return yml_content

        if isinstance(yml_content, list):
            values = []
            for item in yml_content:
                value = self._replace_paths_with_strings(item)
                values.append(value)

            return values

        if isinstance(yml_content, Path):
            return self.data.constants.convert_path_to_string(yml_content)

        if not isinstance(yml_content, dict):
            raise TypeError("Expected a dictionary, list, or Path object.")

        for key, value in yml_content.items():
            evaluated_value = self._replace_paths_with_strings(value)
            yml_content[key] = evaluated_value

        return yml_content

    def get_component_yml_string(self) -> str:
        """
        Get the string representation of the component's docker compose definition.
        This is indented with the intention of being added under a
        top-level services key.
        :return: The string representation of the component's docker compose definition.
        """
        yml_dict = self.create_dictionary()
        component_yml_string = yaml.safe_dump(
            yml_dict, default_flow_style=False, sort_keys=False
        )
        component_yml_string = component_yml_string.rstrip()
        component_yml_string = self._add_indents_to_compose_service(
            component_yml_string
        )
        return component_yml_string

    @staticmethod
    def _add_indents_to_compose_service(service_yml_string: str) -> str:
        """
        Adds indents to the service yml string. This is because docker compose files
        start with a services key. As a result, all the services under it must be
        indented with 2 spaces.
        :param service_yml_string: A top-level string representation of the service.
        :return: The string representation of the service with the correct indentation.
        """
        INDENT_FOR_SERVICE = " " * 2
        service_yml_string = INDENT_FOR_SERVICE + service_yml_string
        service_yml_string = service_yml_string.replace("\n", "\n" + INDENT_FOR_SERVICE)
        return service_yml_string

    def remove_component_from_compose(self) -> None:
        """
        Remove the component from the sigray base compose file.
        """
        with open(self.data.sigray_base_compose_file, "r") as f:
            lines = f.readlines()

        component_start_line = self.NUM_INDENTS_IN_SERVICE_START + self.data.name + ":"
        in_component = False
        actual_lines = []
        for line in lines:
            if line.startswith(component_start_line):
                in_component = True
                continue

            if in_component:
                if not line.startswith(self.NUM_INDENTS_IN_SERVICE):
                    in_component = False
            else:
                actual_lines.append(line)

        new_contents = "".join(actual_lines).rstrip()
        self.data.sigray_base_compose_file.write_text(new_contents)


class ComponentCreator:
    """
    Class for adding new components to CIDER. Only used for development.
    """

    @dataclass
    class FileWithTemplate:
        path: Path
        template: Path | None = None

    def __init__(self, component: ComponentCreationData, config_io: ConfigIO) -> None:
        self.component = component
        self.config_io = config_io
        self.yml_component = ComposeComponentCreator(component)
        self._can_create = False

    @property
    def constants(self) -> PathConstants:
        return self.component.constants

    @property
    def can_create(self) -> bool:
        return self.component.name != "" and self.component.ioc_boot_path != ""

    def create(self) -> None:
        """
        Generate the skeleton file structure required for creating a new component.
        """
        if not self.can_create:
            logger.warning("Cannot create component. Name or boot path is empty.")
            return

        # Remove duplicates in case create has been run before
        self.remove()

        self.create_template_files()
        self.add_ports_to_settings()
        self.update_compose_files()

    def create_template_files(self) -> None:
        """
        Add template files to the component directory.
        """
        folders_to_create = self.get_folders_to_create()
        for folder in folders_to_create:
            folder.mkdir(exist_ok=True)

        files_to_create = self.get_files_to_create()
        for file_with_template in files_to_create:
            if not file_with_template.template:
                file_with_template.path.touch()
            else:
                shutil.copyfile(file_with_template.template, file_with_template.path)

            self.add_executable_permissions(file_with_template.path)

        self.substitute_start_file_variables()

    def add_executable_permissions(self, file: Path) -> None:
        """
        Allows the file to be executed.
        :param file: File to add executable permissions to.
        """
        if file.suffix == ".sh":
            os.chmod(
                file,
                os.stat(file).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH,
            )

    def get_folders_to_create(self) -> list[Path]:
        return [self.component.folder, self.component.common_folder]

    def get_files_to_create(self) -> list[FileWithTemplate]:
        """
        Get the files that need to be created to create the component.
        :return: A list of files to create (and their template files if they have any).
        """
        files_to_create = [
            self.FileWithTemplate(
                self.component.dockerfile, self.component.dockerfile_template
            ),
            self.FileWithTemplate(
                self.component.start_file, self.component.start_file_template
            ),
            self.FileWithTemplate(self.component.service_file),
            self.FileWithTemplate(self.component.usb_file),
        ]
        return files_to_create

    def substitute_start_file_variables(self) -> None:
        """
        Create a new start script for the component.
        """
        content = self.component.start_file.read_text()
        for key, value in self.component.start_file_substitutions.items():
            content = content.replace(key, value)

        self.component.start_file.write_text(content)

    def update_compose_files(self) -> None:
        """
        Add the component and its ports to the sigray_base compose files.
        """
        self._add_component_to_compose()
        self._add_ports_to_common_base_container()

    def _add_component_to_compose(self) -> None:
        """
        Add the component to the sigray base compose file.
        """
        contents = self.component.sigray_base_compose_file.read_text()

        # Add newline between components
        if not contents.endswith("\n"):
            contents += "\n\n"

        component_yml_string = self.yml_component.get_component_yml_string()
        contents += component_yml_string

        self.component.sigray_base_compose_file.write_text(contents)

    def _add_ports_to_common_base_container(self) -> None:
        """
        Add the IOC and telnet ports to the common base container.
        """
        NUM_INDENTS_FOR_PORTS = len(self.yml_component.NUM_INDENTS_IN_SERVICE) + 2
        prefix = " " * NUM_INDENTS_FOR_PORTS + "- "

        with open(self.component.sigray_base_common_compose_file, "r+") as f:
            lines = f.readlines()
            f.seek(0, 0)

            for line in lines:
                past_last_port = "volumes:" in line
                if past_last_port:
                    for port_string in self.yml_component.ports:
                        f.write(f"{prefix}{port_string}\n")

                f.write(line)

    def add_ports_to_settings(self) -> None:
        """
        Add the new IOC and telnet ports to the common settings file.
        """
        port_suffixes = [
            (self.component.ioc_port_name, self.component.PORT_SUFFIX),
            (self.component.telnet_port_name, self.component.TELNET_PORT_SUFFIX),
        ]
        PORT_RANGE_FOR_COMPONENT = 100

        for port_name, suffix in port_suffixes:
            last_port = self.config_io.get_last_occurrence_of_variable_name(suffix)
            last_name = last_port.split("=")[0]
            last_value = last_port.split("=")[1]
            new_port = int(last_value) + PORT_RANGE_FOR_COMPONENT
            self.config_io.add_setting_after_key(port_name, str(new_port), last_name)

    def _remove_ports_from_settings(self) -> None:
        """
        Remove the IOC and telnet ports from the common settings file.
        """
        self.config_io.remove_setting(self.component.ioc_port_name)
        self.config_io.remove_setting(self.component.telnet_port_name)

    def remove(self) -> None:
        """
        Remove a component from CIDER.
        """
        self._remove_files()

        # Remove settings
        self._remove_ports_from_settings()

        # Remove from compose files
        self._remove_ports_from_compose()
        self.yml_component.remove_component_from_compose()

    def _remove_files(self) -> None:
        """
        Remove the files created for the current component.
        """
        if self.component.folder.exists():
            shutil.rmtree(self.component.folder)

        self.component.dockerfile.unlink(missing_ok=True)
        self.component.start_file.unlink(missing_ok=True)

    def _remove_ports_from_compose(self) -> None:
        """
        Remove the IOC and telnet ports from the common compose file.
        """
        with open(self.component.sigray_base_common_compose_file, "r+") as f:
            lines = f.readlines()
            f.seek(0, 0)

            for line in lines:
                if (
                    self.component.ioc_port_name not in line
                    and self.component.telnet_port_name not in line
                ):
                    f.write(line)

            f.truncate()


def create_creator(name: str, ioc_boot_path: Path) -> ComponentCreator:
    set_up_logger(__name__)

    constants = PathConstants()
    config_io = ConfigIO(constants)
    data = ComponentCreationData(name, constants, ioc_boot_path)
    creator = ComponentCreator(data, config_io)
    return creator


if __name__ == "__main__":
    test_creator = create_creator("test_component", "/path/to/ioc_boot")
    test_creator.create()
