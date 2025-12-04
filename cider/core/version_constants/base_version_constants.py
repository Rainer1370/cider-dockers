from abc import ABC, abstractmethod
from pathlib import Path

from cider.core.constants import DockerServiceInfo


class VersionConstants(ABC):
    """
    An abstract base class for version-specific constants, that are required for
    migration.

    Each version of CIDER that has a migration (moves files) should have a subclass of
    this class that defines where files are located for that version.
    """

    def __init__(self, root_path: Path):
        self.root_path = root_path
        self.variation_path_dict = self.create_version_variation_dict()
        self.hdf5_variation_dict = self.create_hdf5_variation_dict()
        self.defect_variation_dict = self.create_defect_variation_dict()

    @property
    @abstractmethod
    def machine_files(self) -> list[Path]:
        """
        A list of where machine files are stored for this version. This is only really
        relevant to the installer.

        Example:
            1.0.0 stores them in settings/machines and settings/common
        :return: A list of paths where machine files are stored.
        """
        raise NotImplementedError

    @property
    @abstractmethod
    def common_settings_file(self) -> Path:
        """
        The path to the common settings file for all machines.
        :return: The path to the common settings file.
        """
        raise NotImplementedError

    @property
    @abstractmethod
    def version(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def get_config_file_path(self, serial_number: str) -> Path:
        """
        Gets the config file path for a machine given the serial number.
        :param serial_number: The serial number of the machine.
        :return: The path to the machine's config file.
        """
        raise NotImplementedError

    @abstractmethod
    def get_machine_compose_file_path(self, serial_number: str) -> Path:
        """
        Gets the compose file path for a machine given the serial number.
        :param serial_number: The serial number of the machine, or if below 1.0.0 the
            machine environment variable in the compose file.
        :return: The path to the machine's compose file.
        """
        raise NotImplementedError

    @abstractmethod
    def get_system_save_folder(self, serial_number: str) -> Path:
        """
        Gets the system save folder for a machine given the serial number.
        :param serial_number: The serial number of the machine.
        :return: The path to the machine's system save folder.
        """
        raise NotImplementedError

    @abstractmethod
    def get_machine_service_file_path(self, serial_number: str) -> Path:
        """
        Gets the machine service file path given the serial number.
        :param serial_number: The serial number of the machine, or if below 1.0.0 the
            machine environment variable in the compose file.
        :return: The path to the machine's service file.
        """
        raise NotImplementedError

    @abstractmethod
    def create_version_variation_dict(self) -> dict[str, list[str]]:
        """
        Creates a dictionary of component to variation file paths for this version.
        Example:
        {
            medm: [ "path/to/medm_variation1", "path/to/medm_variation2" ],
            tucesen: [...]
        }

        :return: The dictionary of component to variation file paths.
        """
        raise NotImplementedError

    @abstractmethod
    def create_hdf5_variation_dict(self) -> dict[str, DockerServiceInfo]:
        """
        Creates a dictionary of HDF5 service names to a data-class that holds
        information for evaluating and migrating the HDF5 variation bind mounts.

        Example:
        {
            photonic: DockerServiceInfo(...),
        }

        :return: The dictionary of HDF5 service names to their variation keys.
        """
        raise NotImplementedError

    @abstractmethod
    def create_defect_variation_dict(self) -> dict[str, DockerServiceInfo]:
        """
        Creates a dictionary of Defect service names to a data-class that holds
        information for evaluating and migrating the Defect variation bind mounts.

        Example:
        {
            defect: DockerServiceInfo(...),
        }

        :return: The dictionary of Defect service names to their variation keys.
        """
        raise NotImplementedError
