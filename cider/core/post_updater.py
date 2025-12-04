from pathlib import Path

from cider.core.config_io import ConfigIO
from cider.core.constants import BasePathConstants, PathConstants
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.logger import set_up_logger
from cider.core.machine_creator import MachineCreator
from cider.core.machine_file_migrator import MachineFileMigrator
from cider.core.migration_versions.update_creator import UpdateCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import NullMachineSelector
from cider.core.version_handler import MachineVersionInfo, VersionHandler


class PostUpdater:
    """
    A class to handle the post-update process of machines. Post updates are updates to
    the machine configuration files after the migration process is complete.
    """

    def __init__(self, root_path: Path | None = None):
        config_io = ConfigIO(PathConstants(root_path))
        self.version_handler = VersionHandler(config_io, root_path=root_path)

        script_adapter = ScriptAdapter(config_io)
        operate_machine = OperateMachine(script_adapter)

        machine_selector = NullMachineSelector(operate_machine)
        machine_creator = MachineCreator(machine_selector)

        self.manager = DockerComposeFileManager(machine_creator)

        current_machine = MachineVersionInfo.create_null_machine()
        machine_migrator = MachineFileMigrator(self.manager, current_machine)
        self.update_creator = UpdateCreator(machine_migrator)

    @property
    def config_manager(self) -> MachineCreator:
        return self.manager.config_manager

    @property
    def machine_file_migrator(self) -> MachineFileMigrator:
        return self.update_creator.machine_file_migrator

    @property
    def config_io(self) -> ConfigIO:
        return self.config_manager.config_io

    @property
    def constants(self) -> BasePathConstants:
        return self.config_io.constants

    @constants.setter
    def constants(self, constants: BasePathConstants) -> None:
        self.config_io.constants = constants

    @property
    def current_machine(self) -> MachineVersionInfo:
        return self.machine_file_migrator.current_machine

    @current_machine.setter
    def current_machine(self, machine: MachineVersionInfo) -> None:
        self.machine_file_migrator.current_machine = machine

    @property
    def root_path(self) -> Path:
        return self.version_handler.root_path

    def post_update_machine(
        self,
        machine_version_info: MachineVersionInfo,
        is_final_machine: bool,
        current_version: str,
    ) -> None:
        """
        Post update the machine with the given version information.
        :param machine_version_info: The machine info to post update.
        :param is_final_machine: A boolean indicating if this is the final machine in
         the current version's update process.
        :param current_version: The current version of the machine.
        """
        updater = self.update_creator.create(
            machine_version_info,
            self.root_path,
            is_final_machine=is_final_machine,
            version_number=current_version,
        )
        self.current_machine = machine_version_info

        self.switch_machine(machine_version_info)

        updater.post_update(is_final_machine)

    def post_update_machines(
        self, machines_to_update: list[str] | None = None, by_start_version: bool = True
    ) -> None:
        """
        Post update all the machines found or given.
        :param machines_to_update: A list of machines to update. If None, all machines
            will be post updated.
        :param by_start_version: If True, will only update machines that have a
            start version key in the config file. If False, will update all machines.
        """
        machines_by_start_version = self.version_handler.get_machines_by_version(
            by_start_version=by_start_version
        )
        if machines_to_update is None:
            machines_to_update = []

        for version in self.version_handler.get_versions():
            version_machines = list(machines_by_start_version.get(version, {}).keys())

            if machines_to_update:
                update_machines = set(version_machines) & set(machines_to_update)
            else:
                update_machines = version_machines

            for i, machine_serial in enumerate(update_machines):
                if machines_to_update and machine_serial not in machines_to_update:
                    continue

                machine_info = self.version_handler.find_machine(
                    machine_serial, machines_by_start_version
                )
                is_final_machine = i == len(update_machines) - 1

                self.post_update_machine(machine_info, is_final_machine, version)

                if version == machine_info.version_number:
                    self.remove_start_version_key(machine_serial)

                self.update_machine_version(
                    machine_serial, version, machines_by_start_version
                )

    def switch_machine(self, machine_info: MachineVersionInfo) -> None:
        """
        Switch to the given machine.
        :param machine_info: The machine information to switch the file migrator to.
        """
        self.manager.select_machine(machine_info.machine_name)
        self.machine_file_migrator.current_machine = machine_info

    def remove_start_version_key(self, machine_serial: str) -> None:
        """
        Remove the start version key from the config file.
        :param machine_serial: The serial number of the machine to remove the key from.
        """
        self.config_io.remove_key_from_config(
            machine_serial, self.version_handler.START_VERSION_KEY
        )

    def update_machine_version(
        self,
        machine_serial: str,
        version: str,
        machine_info_dictionary: dict[str, dict[str, MachineVersionInfo]],
    ) -> None:
        """
        Update the machine version to the given version.
        :param machine_serial: The serial number of the machine to update.
        :param version: The version to update the machine to.
        :param machine_info_dictionary: The dictionary of machine information.
        """
        next_version = self.version_handler.get_next_version(version)
        self.version_handler.update_version_dictionary(
            machine_serial, next_version, machine_info_dictionary, version
        )


def main():
    set_up_logger("PostUpdater")

    config_migrator = PostUpdater()
    config_migrator.post_update_machines(by_start_version=False)


if __name__ == "__main__":
    main()
