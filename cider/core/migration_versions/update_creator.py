from pathlib import Path

from cider.core.machine_file_migrator import MachineFileMigrator
from cider.core.migration_versions.base_updater import AbstractVersionUpdater
from cider.core.migration_versions.version_updater_0_50_0 import VersionUpdater_0_50_0
from cider.core.migration_versions.version_updater_1_0_0 import VersionUpdater_1_0_0
from cider.core.migration_versions.version_updater_1_1_2 import VersionUpdater_1_1_2
from cider.core.version_handler import CiderVersions, MachineVersionInfo


class UpdateCreator:
    """
    A class that creates a `VersionUpdater` based on the machine version info given to
    it.
    """

    def __init__(self, machine_file_migrator: MachineFileMigrator):
        self.machine_file_migrator = machine_file_migrator

    def create(
        self,
        machine_version_info: MachineVersionInfo,
        root_path: Path | None = None,
        is_final_machine: bool = False,
        version_number: str | None = None,
    ) -> AbstractVersionUpdater:
        """
        Creates a `VersionUpdater` based on the machine version info given to it.
        :param machine_version_info: The machine version info to create a version for.
        :param root_path: The root path of the repository.
        :param is_final_machine: A boolean indicating whether the machine is the final
         machine for the version or not.
        :param version_number: The version number to create a version for. If not given,
          it will use the version number from the machine version info.
        :return: The version class if the version number has a specified version
         associated with it.
        """
        if version_number is None:
            version_number = machine_version_info.version_number

        if version_number not in CiderVersions._value2member_map_:
            raise VersionNotFound(f"Version {version_number} not found.")

        updater_class = VersionToUpdaters[version_number]

        updater = updater_class(
            self.machine_file_migrator,
            machine_version_info,
            root_path,
            is_final_machine,
        )

        return updater


VersionToUpdaters: dict[str, type[AbstractVersionUpdater]] = {
    CiderVersions.version_0_50_0: VersionUpdater_0_50_0,
    CiderVersions.version_1_0_0: VersionUpdater_1_0_0,
    CiderVersions.version_1_1_2: VersionUpdater_1_1_2,
}


class VersionNotFound(Exception):
    pass
