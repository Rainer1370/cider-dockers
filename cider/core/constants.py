import logging
import os
import pathlib
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from dotenv import dotenv_values, get_key

from cider.core.utils.meta_enum import MetaEnum

logger = logging.getLogger(__name__)


class ComponentType(Enum, metaclass=MetaEnum):
    ANDOR = "andor"
    APX1 = "apx1"
    ARCHIVER = "archiver"
    BASLER = "basler"
    EIGER = "eiger"
    FLIR = "flir"
    LABJACK = "labjack"
    MANTA_ALIGN = "manta-align"
    MANTA_SAFETY = "manta-safety"
    MEER_TCP = "meer-tcp"
    MEER_USB = "meer-usb"
    MCDAQ = "mcdaq"
    MEDM = "medm"
    PHOTONIC = "photonic"
    PXM1 = "pxm1"
    PLC = "plc"
    SHADOBOX = "shadobox"
    SPINVIEW = "spinview"
    TUCSEN = "tucsen"
    QD = "qd"
    QD_CALIBRATE = "qd-calibrate"
    XIMEA = "ximea"
    XRF1 = "xrf1"
    ZEBRA = "zebra"


@dataclass
class DockerServiceInfo:
    service_name: str
    variation_key: str
    bind_mount_update_stem: str
    new_bind_mount_path: str
    file_names: list[str] = field(default_factory=list)


class BasePathConstants:
    def __init__(self, root_path: Path | None = None):
        """
        Stores the hard-coded file extensions and paths to files and folders that are
        used in our code.
        """

        # Folders
        if root_path is None:
            self._cider_root = Path(os.environ["CIDER_REPO"])
        else:
            self._cider_root = root_path

        self.SETTINGS_FOLDER = self._cider_root / "settings"
        self.MACHINE_COMPOSE_FOLDER = self._cider_root / "machines"
        self.SAVE_FOLDER = self._cider_root / "saves"
        self.COMPONENTS_FOLDER = self._cider_root / "components"
        self.MACHINE_SERVICE_FILES_FOLDER = self._cider_root / "machine_service_files"
        self.IOC_DATA = pathlib.Path("/opt/epics/iocData")
        self.TEST_DATA_FOLDER = self._cider_root / "tests" / "data"
        self.MACHINE_SETTINGS_FOLDER = self.SETTINGS_FOLDER / "machines"
        self.COMMON_SETTINGS_FOLDER = self.SETTINGS_FOLDER / "common"
        self.DEFECT_FILE_FOLDER = self.COMMON_SETTINGS_FOLDER / "defect_files"

        self.ICONS_FOLDER = self._cider_root / "icons"
        self.CIDER_ICON = self.ICONS_FOLDER / "CIDER.png"

        self.MARKDOWN_STYLE_FILE = (
            self._cider_root / "docs" / "md_css" / "markdown_style.txt"
        )
        self.USB_FOLDER = Path("/etc/udev/rules.d")

        # Development
        self.DEVELOPMENT_CONFIG = self._cider_root / "development_config.ini"

        # File endings
        self.MACHINE_SETTINGS_EXTENSION = ".config"
        self.BASE_MACHINE_GLOB = "*base*.yml"
        self.CIDER_REPO_ENV_VAR = "CIDER_REPO"
        self.IOC_DATA_ENV_VAR = "IOC_DATA"

        # Compose Path Relatives
        self.DEFAULT_COMPOSE_PATH_RELATIVE = "../../.."

        # Default Machine
        self.DEFAULT_MACHINE = "offline-dockers"

    def get_variables_used_in_compose_files(
        self,
    ) -> dict[str, Path]:
        """
        Gets the dict of environment variables and the paths they
        represent that are commonly used in the docker compose files.
        :return: Dict of environment variables and their paths.
        """
        return {
            "$" + self.CIDER_REPO_ENV_VAR: self._cider_root,
            "$" + self.IOC_DATA_ENV_VAR: self.IOC_DATA,
        }

    def convert_path_to_string(self, path_to_convert: Path) -> str:
        """
        Converts a path to a string, and if it's relative to the CIDER_REPO it will use
        the $CIDER_REPO variable instead of the evaluated path.
        :param path_to_convert: The path to convert.
        :return: The converted path as a string with the CIDER_REPO variable instead of
         the evaluated state.
        """

        for (
            env_var,
            path,
        ) in self.get_variables_used_in_compose_files().items():
            if path_to_convert.is_relative_to(path):
                relative_path = path_to_convert.relative_to(path)
                return f"{env_var}/{relative_path}"
        else:
            return str(path_to_convert)

    def convert_string_to_path(self, path_to_convert: str) -> Path:
        """
        Converts a string to a Path object, replacing common paths with its environment
        variable. Generally used when parsing compose files.
        :param path_to_convert: The string to convert.
        :return: The converted path as a Path object.
        """
        converted_string = path_to_convert
        for (
            env_var,
            path,
        ) in self.get_variables_used_in_compose_files().items():
            converted_string = converted_string.replace(env_var, str(path))

        return Path(converted_string)

    @property
    def COMMON_SETTINGS_FILE(self) -> Path:
        return self.SETTINGS_FOLDER / "base_environment.config"

    @property
    def SELECTED_MACHINE_CONFIG_FILE(self) -> Path:
        return self.SETTINGS_FOLDER / "current_machine" / "environment.config"

    def get_config_file_path(self, serial_number: str) -> Path:
        """
        Get the config file for the selected machine.
        :param serial_number: The serial number of the machine.
        :return: The path to the selected machine's config file.
        """
        return self.MACHINE_SETTINGS_FOLDER / serial_number / "environment.config"

    def get_all_selected_machine_config_paths(self) -> list[Path]:
        """
        Gets all the paths to the selected machine config files.
        :return: A list of paths to each selected machine config file.
        """
        return [self.SELECTED_MACHINE_CONFIG_FILE]

    def get_all_compose_files(self) -> set[Path]:
        """
        Get the paths to all the docker compose files in the components folder.
        :return: A set of paths to all docker compose files
        """
        return set(self.COMPONENTS_FOLDER.glob("**/compose.yml"))

    def get_machine_alias(self, serial_number: str) -> str:
        """
        Gets the $MACHINE value for a machine which can be different from its actual
        serial number, hence the alias.
        :param serial_number: The serial number of the machine.
        :return: The alias of the machine.
        """
        config_file = self.get_config_file_path(serial_number)
        settings = dotenv_values(config_file)

        machine_alias = settings.get("MACHINE", serial_number)
        return machine_alias

    def get_component_defect_files_folder(self, component: ComponentType) -> Path:
        """
        Get the path to the component's defect_files folder. This generally contains
        the defect files folder for all saved detectors.
        :param component: Component who's defect_files folder we want.
        :return: Path to the component's defect_files folder.
        """
        return self.DEFECT_FILE_FOLDER / component.value

    def get_defect_files_folder(
        self, component: ComponentType, detector_id: str
    ) -> Path:
        """
        Get the path to a detector's defect files folder.
        :param component: The detector's componenent type
        :param detector_id: Unique id of the detector (usually its serial number)
        :return: Path to the detector's defect files folder
        """
        return self.get_component_defect_files_folder(component) / detector_id

    def get_machine_settings_folder(self, serial_number: str) -> Path:
        """
        Get the path to the folder where the settings for a specific machine are stored.
        :param serial_number: The serial number of the machine.
        :return: The path to the machine settings folder.
        """
        return self.MACHINE_SETTINGS_FOLDER / serial_number

    def get_system_save_folder(self, serial_number: str) -> Path:
        """
        Gets the path to the folder where the system saves are stored.
        :param serial_number: The serial number of the machine.
        :return: The path to the system saves folder.
        """
        return self.MACHINE_SETTINGS_FOLDER / serial_number / "saves"

    def get_machine_components_folder(self, serial_number: str) -> Path:
        """
        Get the path to the folder where the components for a specific machine are
         stored.
        :param serial_number: The serial number of the machine.
        :return: The path to the machine components folder.
        """
        return self.MACHINE_SETTINGS_FOLDER / serial_number / "components"

    def get_base_machine_dir(self) -> Path:
        """
        Gets the directory that holds the base-machine and base-components yml files.
        :return: The path to the parent directory that holds the base machine yml files.
        """
        return self.MACHINE_SETTINGS_FOLDER / "base_machine"

    def get_current_machine_config(self) -> Path:
        """
        Gets the config file for the currently selected machine.
        :return: The path to the config file.
        """
        if not self.SELECTED_MACHINE_CONFIG_FILE.exists():
            logger.error("No machine selected.")
            raise FileNotFoundError

        current_machine_folder = self.get_current_machine_folder()
        source_link = self.SELECTED_MACHINE_CONFIG_FILE.readlink()

        return (current_machine_folder / source_link).resolve()

    def get_machine_compose_file_path(self, serial_number: str) -> Path:
        """
        Gets the file path to the location of compose file with the given serial number.
        :param serial_number: The serial number of the machine.
        :return: The path to the compose file of the machine given.
        """
        return self.MACHINE_SETTINGS_FOLDER / serial_number / "compose.yml"

    @staticmethod
    def get_machine_name_from_path(config_path: Path) -> str:
        """
        Get the machine name from the config file path.
        :param config_path: The path to the machine's config file.
        :return: The machine name.
        """
        return config_path.parent.stem

    def get_current_machine_folder(self) -> Path:
        """
        Gets the path to the folder where the symlinks for the currently selected
        machine are.
        :return: The path to the folder that holds the currently selected machine
         symlinks.
        """
        return self.SETTINGS_FOLDER / "current_machine"

    def get_current_machine_name(self) -> str:
        """
        Get the name of the currently selected machine.
        :return: The name of the currently selected machine.
        """
        current_machine_config = self.get_current_machine_config()
        return get_key(current_machine_config, "MACHINE_SERIAL")

    def get_machine_service_file_path(self, serial_number: str) -> Path:
        """
        Gets the path machine service file.
        :param serial_number: The serial number of the machine to get the machine
         service file for.
        :return: The path to the machine service file.
        """
        return self.get_machine_settings_folder(serial_number) / "service.sh"


class PathConstants(BasePathConstants):
    """
    The most up-to-date path constants for the CIDER project.
    """

    def __init__(self, root_path: Path | None = None):
        super().__init__(root_path)
