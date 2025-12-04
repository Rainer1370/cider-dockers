from abc import ABC, abstractmethod
from pathlib import Path

from dotenv import set_key

from cider.core.config_io import ConfigIO
from cider.core.constants import BasePathConstants, PathConstants
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.machine_file_migrator import MachineFileMigrator
from cider.core.save_load_manager import SaveLoadManager
from cider.core.version_handler import MachineVersionInfo, VersionHandler


class AbstractVersionUpdater(ABC):
    """
    A version updater class that updates the machine to the next version.
    """

    def __init__(
        self,
        machine_file_migrator: MachineFileMigrator,
        machine_version_data: MachineVersionInfo,
        root_path: Path | None = None,
        is_final_machine: bool = False,
    ):
        self.machine_file_migrator = machine_file_migrator
        self.machine_version_data = machine_version_data
        self.root_path = root_path
        self.is_final_machine = is_final_machine
        self.latest_constants = PathConstants(self.root_path)

    @property
    @abstractmethod
    def current_version(self) -> BasePathConstants:
        raise NotImplementedError

    @property
    @abstractmethod
    def next_version(self) -> BasePathConstants:
        raise NotImplementedError

    @property
    def machine_name(self) -> str:
        return self.machine_version_data.machine_name

    @property
    def config_io(self) -> ConfigIO:
        return self.machine_file_migrator.config_io

    @property
    def manager(self) -> DockerComposeFileManager:
        return self.machine_file_migrator.manager

    @property
    def save_load_manager(self) -> SaveLoadManager:
        return self.machine_file_migrator.save_load_manager

    @property
    def config_manager(self) -> MachineCreator:
        return self.machine_file_migrator.config_manager

    @property
    def constants(self) -> BasePathConstants:
        return self.manager.constants

    def update(self, skip_base_files: bool = False) -> None:
        """
        Updates the machine to the next version.
        :param skip_base_files: A flag to skip the base files like Docker_env.list or
         compose.base_machine.yml, will delete these items from the repository.
        """

    def post_update(self, is_final_machine: bool) -> None:
        """
        Post update function to be called after all version updates are ran.
        """

    @staticmethod
    def update_machine_version_number(machine_meta_data: MachineVersionInfo) -> None:
        """
        Updates the version number for the current machine.
        :param machine_meta_data: A data-class that holds the data for which machine to
         update the version number for.
        """
        new_version = machine_meta_data.next_version_number

        set_key(
            machine_meta_data.machine_config_path,
            VersionHandler.VERSION_KEY,
            new_version,
        )
