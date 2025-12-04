import logging
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Generator, Self

from dotenv import dotenv_values
from packaging.version import Version

from cider.core.config_io import ConfigIO
from cider.core.utils.event import Event
from cider.core.version_constants.base_version_constants import VersionConstants

logger = logging.getLogger(__name__)


class CiderVersions(StrEnum):
    version_0_50_0 = "0.50.0"
    version_1_0_0 = "1.0.0"
    version_1_1_2 = "1.1.2"


@dataclass
class MachineVersionInfo:
    machine_name: str
    version_number: str
    next_version_number: str | None
    machine_config_path: Path
    start_version: str

    @classmethod
    def create_null_machine(cls) -> Self:
        return cls(
            machine_name="NULL MACHINE",
            version_number=CiderVersions.version_0_50_0,
            next_version_number=None,
            machine_config_path=Path(),
            start_version=CiderVersions.version_0_50_0,
        )


class VersionHandler:
    VERSION_KEY = "VERSION"
    START_VERSION_KEY = "START_VERSION"
    _DEFAULT_MACHINE = "offline-dockers"

    def __init__(self, config_io: ConfigIO, root_path: Path | None = None):
        self.config_io = config_io

        if root_path is None:
            self.root_path = Path(__file__).parent.parent.parent
        else:
            self.root_path = root_path

        self.version_constants_updated = Event()

        self.machines_by_version = self.get_machines_by_version()

    @staticmethod
    def get_versions() -> list[str]:
        return sorted([version for version in CiderVersions], key=Version)

    def get_next_version(self, current_version: str) -> str | None:
        """
        Get the next version number from the CiderVersions enum.
        :param current_version: The version number to get the next version for.
        :return: The next version number.
        """
        versions = self.get_versions()

        if current_version in versions:
            idx = versions.index(current_version)
            if idx + 1 < len(versions):
                return versions[idx + 1]
            else:
                return current_version
        return None

    def update_machines(self) -> None:
        """
        Sets the machines_by_version dictionary with the updated machines that are
        found in the repository.
        """
        self.machines_by_version = self.get_machines_by_version()

    def get_machines(self) -> list[str]:
        """
        Gets all the machines in the machine_by_version dictionary.
        :return: A list of all the machines.
        """
        machines = []
        for version in self.machines_by_version.values():
            for machine_name in version:
                machines.append(machine_name)

        return machines

    def get_highest_version(self) -> str:
        """
        Gets the highest version number from the CiderVersions enum.
        :return: The highest version number.
        """
        return self.get_versions()[-1]

    def find_machine(
        self,
        machine_serial: str,
        machine_dictionary: dict[str, dict[str, MachineVersionInfo]] | None = None,
    ) -> MachineVersionInfo:
        """
        Finds the given machine inside the machines_by_version dictionary.
        :param machine_serial: The machine serial number to find.
        :param machine_dictionary: The dictionary of machines to search in else will
            search in the machines_by_version dictionary.
        :return: The MachineVersionInfo of the machine.
        """
        if machine_dictionary is None:
            machine_dictionary = self.machines_by_version

        for version in machine_dictionary.values():
            for machine_name, machine_info in version.items():
                if machine_name == machine_serial:
                    return machine_info

        raise FileNotFoundError(f"Could not find machine {machine_serial}.")

    def get_machines_by_version(
        self, by_start_version: bool = False
    ) -> dict[str, dict[str, MachineVersionInfo]]:
        """
        This will return all the machine config files in the settings folder.
        :param by_start_version: A flag to indicate if the machines should be grouped by
         start version instead of version number.
        :return: A dictionary of all the machine config files. In the format:
            {version_number: {machine_name: machine_info}}
        """
        machines = self.config_io.get_existing_config_files(self.root_path)

        for _, constants in self.iter_version_constants():
            if constants.common_settings_file in machines:
                # Remove the base environment from the list of machines as it's not a
                # machine
                machines.remove(constants.common_settings_file)

        found_machines = {}
        for machine in machines:
            # Skip the dist folder
            if "/dist/" in str(machine) or machine.is_symlink():
                continue

            machine_version_number = self.get_version_number(machine)

            start_version = self.get_start_version(machine)
            if by_start_version and not start_version:
                continue

            next_version_number = self.get_next_version(machine_version_number)
            machine_name = self.get_machine_name(machine, machine_version_number)

            machine_info = MachineVersionInfo(
                machine_name,
                machine_version_number,
                next_version_number,
                machine,
                start_version,
            )

            version_key = machine_version_number
            if by_start_version:
                version_key = start_version

            version = found_machines.get(version_key, {})
            version[machine_name] = machine_info

            found_machines[version_key] = version

        return found_machines

    def update_version_dictionary(
        self,
        machine_serial: str,
        new_version: str,
        machine_dictionary: dict[str, dict[str, MachineVersionInfo]] | None = None,
        current_version: str | None = None,
    ) -> None:
        """
        Move a machine to a new version.
        :param machine_serial: The serial number of the machine to move.
        :param new_version: The version to move the machine to.
        :param machine_dictionary: The dictionary of machines to update.
        :param current_version: The current version of the machine to move.
        """
        if machine_dictionary is None:
            machine_dictionary = self.machines_by_version

        machine_info = self.find_machine(machine_serial, machine_dictionary)

        if current_version is None:
            current_version = machine_info.version_number

        machine_dictionary[current_version].pop(machine_serial)

        if not any(machine_dictionary[current_version]):
            machine_dictionary.pop(current_version)

        # Update the machine info with the new version
        machine_info.version_number = new_version
        machine_info.next_version_number = self.get_next_version(new_version)

        # Add the machine to the new version
        version = machine_dictionary.get(new_version, {})
        version[machine_serial] = machine_info
        machine_dictionary[new_version] = version

    def get_start_version(self, machine_config_path: Path) -> str:
        """
        Get the start version of the machine from the machine's configuration file.
        :param machine_config_path: The machine's configuration path to get the start
         version from.
        :return: The start version of the machine.
        """
        configuration_values = self.config_io.load_config(
            "", config_path=machine_config_path
        )
        return configuration_values.get(self.START_VERSION_KEY, None)

    def get_version_number(self, machine_config_path: Path) -> str:
        """
        Get the version number of the current machine, from the current machine
        configuration file.
        :return: The version number of the current machine. Or a default version if not
         found. The default represents the lowest version number, and represents the
         file structure before this VERSION key was added to the config file.
        """

        configuration_values = dotenv_values(machine_config_path)
        return configuration_values.get(
            self.VERSION_KEY, CiderVersions.version_0_50_0.value
        )

    @staticmethod
    def get_machine_name(config_path: Path, version_number: str) -> str:
        """
        Get the name of the machine from the machine's configuration file name, or
        parent directory.
        :param config_path: The configuration file of the machine.
        :param version_number: The version number of the machine.
        :return: The name of the machine.
        """
        if config_path.is_symlink():
            config_path = config_path.readlink()

        if version_number == CiderVersions.version_0_50_0:
            return config_path.stem
        else:
            return config_path.parent.stem

    def iter_version_constants(
        self, is_reversed: bool = False
    ) -> Generator[tuple[str, VersionConstants], None, None]:
        """
        Iterates through each version and returns the version constants.
        :return: A tuple of the version and version constants for each version found.
        """
        version_constants = VersionConstants.__subclasses__()

        version_instances = [instance(self.root_path) for instance in version_constants]
        sorted_versions = sorted(
            version_instances,
            key=lambda x: Version(x.version),
            reverse=is_reversed,
        )

        for version in sorted_versions:
            yield version.version, version
