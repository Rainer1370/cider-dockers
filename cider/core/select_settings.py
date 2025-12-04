import logging
import shutil
from pathlib import Path
from typing import Any, Protocol

from dotenv import load_dotenv

from cider.core.config_io import ConfigIO
from cider.core.constants import BasePathConstants
from cider.core.logger import set_up_logger
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.yaml_parser import YamlParser

logger = logging.getLogger(__name__)


class MachineSelectorProtocol(Protocol):
    """
    Interface for the selecting a machine.
    """

    def __init__(self, operate_machine: OperateMachine) -> None:
        self.operate_machine = operate_machine

    @property
    def constants(self) -> BasePathConstants:
        return self.operate_machine.constants

    @property
    def yaml_parser(self) -> YamlParser:
        return self.operate_machine.yaml_parser

    @property
    def current_machine_folder(self) -> Path:
        return Path()

    def select_machine(self, serial_number: str | None) -> None:
        pass


class NullMachineSelector(MachineSelectorProtocol):
    """
    Fake MachineSelector used for tests and for checking on machines.
    Does not actually change the current machine, because it does not actually
    update the symbolic links.
    """

    def __init__(self, operate_machine: OperateMachine) -> None:
        super().__init__(operate_machine)
        self.fake_machine = ""

    @property
    def current_machine_folder(self) -> Path:
        folder = self.constants.get_machine_settings_folder(self.fake_machine)
        return folder

    def select_machine(self, serial_number: str | None) -> None:
        self.fake_machine = serial_number


class MachineSelector(MachineSelectorProtocol):
    """
    Changes the current machine for CIDER. The current machine
    is signified by a symbolic link.

    Also updates links to the current machine's build and run files. This
    is only used for easy access for users who can't or don't want
    to use the GUI.
    """

    def __init__(self, operate_machine: OperateMachine) -> None:
        super().__init__(operate_machine)

    @property
    def yaml_parser(self) -> YamlParser:
        return self.operate_machine.yaml_parser

    @property
    def current_machine_folder(self) -> Path:
        return self.constants.get_current_machine_folder()

    @staticmethod
    def link_file(symlink_location: Path, symlink_target: Path) -> None:
        """
        Creates a symlink at the given location pointing to the given target.
        :param symlink_location: The location the symlink will reside.
        :param symlink_target: The file/folder the symlink will point to.
        """
        if not symlink_target.exists():
            logger.error(f"File {symlink_target} does not exist.")
            raise FileNotFoundError

        target_is_dir = symlink_target.is_dir()

        if symlink_location.is_symlink():
            symlink_location.unlink()

        symlink_location.parent.mkdir(parents=True, exist_ok=True)
        if symlink_location.exists():
            if symlink_location.is_dir():
                shutil.rmtree(symlink_location)
            else:
                symlink_location.unlink()

        symlink_location.symlink_to(symlink_target, target_is_directory=target_is_dir)

    def link_machine_files(self, machine_serial: str) -> None:
        """
        Link machine-specific files--basically anything that is not a build file
        or runtime file.
        :param machine_serial: Serial number of the machine we are switching to.
        """
        self.link_config_file(machine_serial)

        files = [
            self.constants.get_machine_compose_file_path(machine_serial),
            self.constants.get_machine_service_file_path(machine_serial),
            self.constants.COMMON_SETTINGS_FILE,
        ]
        for file in files:
            symlink_location = self.current_machine_folder / file.name
            self.link_file(symlink_location, file)

    def link_config_file(self, machine_serial: str) -> None:
        """
        Links the config's build files in the current machine folder.
        :param machine_serial: The machine's serial we are switching to.
        """
        machine_config_file = self.constants.get_config_file_path(machine_serial)

        for symlink_location in self.constants.get_all_selected_machine_config_paths():
            self.link_file(symlink_location, machine_config_file)
            logger.info(f"Linking {symlink_location} to {machine_config_file}")

    def link_build_files(
        self, machine_compose_definition: dict[str, Any], component_name: str
    ) -> None:
        """
        Links the build files for the machine to the current machine folder.
        :param machine_compose_definition: The machine's service definitions used to
         determine the build files.
        :param component_name: The name of the component to link the build files for.
        """
        build_contexts = set()

        for service_name, service_definition in self.yaml_parser.iter_services(
            machine_compose_definition
        ):
            build_context = service_definition.get("build", {}).get("context")
            if build_context:
                build_contexts.add(Path(build_context))

        for file in build_contexts:
            symlink_location = (
                self.current_machine_folder / "build" / component_name / file.name
            )
            self.link_file(symlink_location, file)

    def link_runtime_files(
        self, machine_compose_definition: dict[str, Any], component_name: str
    ) -> None:
        """
        Links the CIDER runtime files (bind mounts) to the current machine folder.
        :param machine_compose_definition: The machine's service definitions used to
         determine the runtime files.
        :param component_name: The name of the component to link the runtime files for.
        """
        runtime_files: set[Path] = set()
        for service_name, service_definition in self.yaml_parser.iter_services(
            machine_compose_definition
        ):
            bind_mounts = service_definition.get("volumes", {})
            for volume in bind_mounts:
                bind_mount_source = volume["source"]
                if "cider" in bind_mount_source:
                    runtime_files.add(Path(bind_mount_source))

        for file in runtime_files:
            if file.exists():
                symlink_location = (
                    self.current_machine_folder / "runtime" / component_name / file.name
                )

                self.link_file(symlink_location, file)

    def update_environment(self) -> None:
        """
        Updates the environment based on the current symlinks that point to the selected
        machine.
        """
        load_dotenv(self.constants.COMMON_SETTINGS_FILE, override=True)
        load_dotenv(self.constants.SELECTED_MACHINE_CONFIG_FILE, override=True)

    def get_components_from_machine(self, serial_number: str) -> list[str]:
        """
        Gets the components from the machine's config file.
        :param serial_number: The machine's serial number to get all the components
         from.
        :return: A list of the components defined in the machine's compose file.
        """
        machine_definition = self.operate_machine.get_config(serial_number)
        return self.yaml_parser.get_service_keys(machine_definition)

    def select_machine(self, serial_number: str | None) -> None:
        """
        Changes the currently selected machine, if no serial number is given will
        select the default machine.
        :param serial_number: Serial number of the machine to select.
        """
        if not serial_number:
            logger.info(
                f"No Machine Selected; Defaulting to {self.constants.DEFAULT_MACHINE}"
            )
            serial_number = self.constants.DEFAULT_MACHINE

        if self.current_machine_folder.exists():
            shutil.rmtree(self.current_machine_folder)

        self.current_machine_folder.mkdir(parents=True, exist_ok=True)

        self.link_machine_files(serial_number)

        # Get components per machine to make sure their dependencies are found properly
        for component in self.get_components_from_machine(serial_number):
            component_definition = self.operate_machine.get_config(
                serial_number, component
            )
            self.link_build_files(component_definition, component)
            self.link_runtime_files(component_definition, component)

        logger.info(f"Created links in {self.current_machine_folder}")

        self.update_environment()


def main():
    set_up_logger(__name__)
    config_io = ConfigIO()
    script_adapter = ScriptAdapter(config_io)

    operate_machine = OperateMachine(script_adapter)

    select_settings = MachineSelector(operate_machine)
    select_settings.select_machine("mx-4127")


if __name__ == "__main__":
    main()
