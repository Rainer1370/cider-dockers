import logging
import traceback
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
from cider.core.version_constants.base_version_constants import VersionConstants
from cider.core.version_handler import CiderVersions, MachineVersionInfo, VersionHandler

logger = logging.getLogger(__name__)


class CiderMigrator:
    """
    Class for migrating configurations of older CIDER versions to newer versions.
    """

    def __init__(
        self,
        root_path: Path | None = None,
        output_folder: Path | None = None,
        stop_version: str | None = None,
        skip_base_files: bool = True,
    ) -> None:
        self.output_folder = output_folder

        # This will skip migrating items like Docker_env.list and base_machine.yml in
        #  migration
        self.skip_base_files = skip_base_files

        constants = PathConstants(root_path)
        self.config_io = ConfigIO(constants)

        self.version_handler = VersionHandler(self.config_io, root_path=root_path)
        self.stop_version = self.get_stop_version(stop_version)

        script_runner = ScriptAdapter(self.config_io)

        operate_machine = OperateMachine(script_runner)
        machine_selector = NullMachineSelector(operate_machine)

        self.config_manager = MachineCreator(machine_selector)

        self.manager = DockerComposeFileManager(self.config_manager)

        null_machine = MachineVersionInfo.create_null_machine()
        self.machine_migrator = MachineFileMigrator(self.manager, null_machine)
        self.update_creator = UpdateCreator(self.machine_migrator)

    @property
    def version_number(self) -> str:
        return self.current_machine.version_number

    @property
    def constants(self) -> BasePathConstants:
        return self.config_io.constants

    @constants.setter
    def constants(self, value: BasePathConstants) -> None:
        self.config_io.constants = value

    @property
    def current_machine(self) -> MachineVersionInfo:
        return self.machine_migrator.current_machine

    @current_machine.setter
    def current_machine(self, value: MachineVersionInfo) -> None:
        self.machine_migrator.current_machine = value

    @property
    def version_constants(self) -> VersionConstants | None:
        return self.machine_migrator.current_version_constants

    @version_constants.setter
    def version_constants(self, new_constants: VersionConstants):
        self.machine_migrator.current_version_constants = new_constants

    @property
    def next_version_number(self) -> str:
        return self.current_machine.next_version_number

    @property
    def machines_by_version(self) -> dict[str, dict[str, MachineVersionInfo]]:
        return self.version_handler.machines_by_version

    def switch_machine(self, machine_serial: str) -> None:
        """
        Switches the current machine to the given machine.
        :param machine_serial: The machine to switch to.
        """
        self.current_machine = self.version_handler.find_machine(machine_serial)

    def get_stop_version(self, stop_version: str | None = None) -> str:
        """
        Sets the version to stop at when migrating machines.
        :param stop_version: The stop version to migrate to or None in which case it
         will migrate to the highest version.
        """
        if stop_version is None:
            return self.version_handler.get_highest_version()

        if stop_version in CiderVersions:
            return stop_version
        else:
            raise ValueError(f"Invalid stop version: {stop_version}")

    def migrate_machine(
        self,
        machine_serial: str,
        is_final_machine: bool = True,
    ) -> None:
        """
        Migrates the machine to the latest version.
        :param machine_serial: The machine to migrate.
        :param is_final_machine: A flag to determine if the machine is the last one in
         migration stage or not. This will be used to run clean-up steps.
        """
        self.switch_machine(machine_serial)

        updater = self.update_creator.create(
            self.current_machine,
            root_path=self.version_handler.root_path,
            is_final_machine=is_final_machine,
        )

        # Update version constants for machine file migrator
        self.version_constants = updater.current_version

        if self.current_machine.next_version_number == self.stop_version:
            skip_base_files = self.skip_base_files
        else:
            skip_base_files = False

        updater.update(
            skip_base_files=skip_base_files,
        )

        # Update the machine's version in the version dictionary
        self.version_handler.update_version_dictionary(
            self.current_machine.machine_name, self.current_machine.next_version_number
        )

        if not is_final_machine:
            return

        # Copy over any local changes to the output folder if given
        if (
            self.output_folder
            and self.current_machine.next_version_number == self.stop_version
        ):
            self.copy_local_changes_to_path(updater.next_version, self.output_folder)

        # Don't copy over the base-machine files if a test as it would change the
        # repository
        self.machine_migrator.remove_modified_files()

    def migrate_machines(
        self,
        machines: list[str],
    ) -> None:
        """
        Migrates the list of machines to the next version.
        :param machines: The list of machines to migrate to the next version.
        """
        for i, machine in enumerate(machines):
            is_final_machine = i == len(machines) - 1
            self.migrate_machine(machine, is_final_machine)

    def copy_local_changes_to_path(
        self,
        version_constants: VersionConstants,
        destination_path: Path,
    ) -> None:
        """
        Copies the local changes from the version constants to the given path.
        :param version_constants: The version constants to copy the local changes from.
        :param destination_path: The path to copy the local changes to.
        """
        for file in version_constants.machine_files:
            destination_file = destination_path / file.relative_to(
                version_constants.root_path
            )
            self.machine_migrator.copy_file(file, destination_file, remove_files=False)

    def add_start_version_to_machine_configurations(
        self, machines_to_update: list[str] | None = None
    ) -> None:
        """
        Adds the start version to the machine configurations. This is used to determine
        what version to start the post-updates from.
        :param machines_to_update: A list of machines to update. If None, all machines
         will be updated.
        """
        for version in self.version_handler.get_versions():
            if version == self.stop_version:
                break
            version_machines = self.machines_by_version.get(version, {})
            for machine in version_machines.values():
                if (
                    machines_to_update is None
                    or machine.machine_name in machines_to_update
                ):
                    self.config_io.set_key_in_config(
                        machine.machine_name,
                        self.version_handler.START_VERSION_KEY,
                        version,
                        machine.machine_config_path,
                    )

    def update_machines(
        self,
        machines: list[str] | None = None,
    ) -> None:
        """
        Migrates all given machines to the latest version, if none are given it will
        migrate all machines.
        :param machines: The list of machines to migrate, or None to migrate all
         machines.
        """
        self.add_start_version_to_machine_configurations(machines)

        versions = self.version_handler.get_versions()
        for version in versions:
            version_machines = list(self.machines_by_version.get(version, {}).keys())

            machines_to_update = []
            if machines is None:
                machines_to_update = version_machines
            elif isinstance(machines, list):
                machines_to_update = [
                    machine for machine in machines if machine in version_machines
                ]

            self.migrate_machines(machines_to_update)


if __name__ == "__main__":
    try:
        set_up_logger("Migrator")
        skip_base_files_in_migration = False
        migrator = CiderMigrator(skip_base_files=skip_base_files_in_migration)

        update_components_in_migration = True
        migrator.update_machines()

    except Exception as e:
        logger.error(e)
        traceback.print_exc()
