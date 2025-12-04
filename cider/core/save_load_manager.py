import logging
import re
import shutil
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from cider.core.config_io import ConfigIO
from cider.core.constants import ComponentType, PathConstants
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.core.udev_rules import UdevRules
from cider.core.utils.utils import find_text
from cider.core.yaml_parser import YamlParser

logger = logging.getLogger(__name__)


@dataclass
class AutoSaveContent:
    file_name: str
    source_file_path: Path
    destination_file_path: Path
    previous_content: str
    new_content: str


@dataclass
class MachineSaveData:
    AUTOSAVE_FILE_EXTENSION = ".sav"
    AUTOSAVE_FILE_PATTERN = "*.sav*"

    machine: str | None = None
    _files: dict[str, set[Path]] = field(default_factory=dict)
    _component_folders: dict[str, Path] = field(default_factory=dict)
    _components: set[str] = field(default_factory=set)

    @property
    def component_autosave_folders(self) -> dict[str, Path]:
        return self._component_folders

    @component_autosave_folders.setter
    def component_autosave_folders(self, component_folders: dict[str, Path]) -> None:
        self._component_folders = component_folders
        self._files = {}
        for component_name, folder in component_folders.items():
            if not folder.exists():
                self._files[component_name] = set()
                continue

            autosave_files = set(folder.rglob(self.AUTOSAVE_FILE_PATTERN))
            self._files[component_name] = autosave_files

        self._components = set(self._component_folders.keys())

    @property
    def files(self) -> dict[str, set[Path]]:
        return self._files

    @property
    def components(self) -> set[str]:
        return self._components

    def get_component_files(self, component: str) -> set[Path]:
        return self.files.get(component, set())

    def get_component_folder(self, component: str) -> Path | None:
        return self.component_autosave_folders.get(component)

    def get_components_with_files(self) -> set[str]:
        """
        Get all components that actually have files saved.
        :return: A list of components that saved files.
        """
        return {component for component, files in self.files.items() if files}

    def get_timestamps(self, component: str) -> set[str]:
        """
        Get all timestamps for a given component.
        :param component: The component to get timestamps for.
        :return: A set of timestamps found in the component's autosave files.
        """
        timestamps = set()
        autosave_files = self.get_component_files(component)
        for timestamped_file in autosave_files:
            split_suffix = timestamped_file.suffix.split("_")
            if len(split_suffix) > 1:
                timestamp = split_suffix[-1]
                timestamps.add(timestamp)

        return timestamps

    def get_filenames_with_stripped_timestamps(
        self, component: str, timestamp: str = ""
    ) -> dict[str, Path]:
        """
        Get a dict of names of the autosave files (without their timestamps)
        and the paths to their actual files.
        :param component: Component to get the files for.
        :param timestamp: The timestamp of the files we want to get.
        :return:
        """
        files = self.get_files_with_timestamp(component, timestamp)

        stripped_files = {}
        for file in files:
            name = SaveLoadManager.get_filename_without_timestamp(file)
            stripped_files[name] = file

        return stripped_files

    def get_files_with_timestamp(
        self, component: str, timestamp: str = ""
    ) -> set[Path]:
        """
        Get all files for a given component with the given timestamp.
        :param component: The component to get files for.
        :param timestamp: The timestamp to filter files by.
            For example, "240708-171506" or "cider".
        :return: A set of files with the given timestamp.
        """
        if timestamp != "":
            timestamp = f"_{timestamp}"

        extension = f"{self.AUTOSAVE_FILE_EXTENSION}{timestamp}"
        filtered_files = set()

        for file in self.get_component_files(component):
            if file.suffix.endswith(extension):
                filtered_files.add(file)

        return filtered_files


@dataclass
class SaveLoadData:
    """
    A data class for keeping track of the data needed to do auto saves.
    """

    source_dir: str | None = None
    machine_to_save_to: str | None = None

    component: str | None = None
    timestamp: str | None = None
    _files_to_save_dict: dict[str, dict[str, Path]] = field(default_factory=dict)
    files_to_save: set[str] = field(default_factory=set)

    def __str__(self) -> str:
        print_message = ""
        for key, item in self.__dict__.items():
            print_message += f"{key}: {item}\n"
        return print_message

    @property
    def files_to_save_dict(self) -> dict[str, dict[str, Path]]:
        return self._files_to_save_dict

    @files_to_save_dict.setter
    def files_to_save_dict(self, value: dict[str, dict[str, Path]]) -> None:
        self._files_to_save_dict = value

        all_keys = {
            file for component_files in value.values() for file in component_files
        }
        self.files_to_save = all_keys


class SaveLoadManager:
    CURRENTLY_USED_SETTINGS = "Currently Used Settings"
    ALL_COMPONENTS = "All Components"
    CURRENT_SAVE = "Current Save"
    DELIMITER = "/"
    _EPICS_ARRAY_PREFIX = "@array@"
    _PV_COMMENT_DELIMS = {"#", "!"}
    _PV_NOT_FOUND_VALUE = "Search Issued"

    def __init__(self, machine_creator: MachineCreator):
        self.config_manager = machine_creator

        self._timestamps: list[str] = []
        self.can_save_load = False
        self.save_load_data = SaveLoadData()
        self._components: list[str] = []
        self.changed_component_output: dict[str, list[AutoSaveContent]] = {}

        self._source_machine = MachineSaveData()
        self._destination_machine = MachineSaveData()

        self.currently_used_machine = self.create_machine_data(
            self.CURRENTLY_USED_SETTINGS
        )

    @property
    def constants(self) -> PathConstants:
        return self.config_manager.config_io.constants

    @property
    def config_io(self) -> ConfigIO:
        return self.config_manager.config_io

    @property
    def script_runner(self) -> ScriptAdapter:
        return self.config_manager.script_runner

    @property
    def yaml_parser(self) -> YamlParser:
        return self.config_manager.machine_selector.yaml_parser

    @property
    def existing_machines(self) -> list[str]:
        return self.config_manager.existing_machines

    @property
    def source_machines(self) -> list[str]:
        """
        Returns a list of machines with the special option of Currently Used Setting
        which represents using IOC_DATA as a source
        :return: A list of strings that are the valid sources for the user to pick from
        """
        return [self.CURRENTLY_USED_SETTINGS] + self.existing_machines

    @property
    def selected_machine(self) -> str:
        return self.config_manager.serial_number

    @property
    def source_dir(self) -> str:
        return self.save_load_data.source_dir

    @source_dir.setter
    def source_dir(self, value: str) -> None:
        self.save_load_data.source_dir = value
        self.change_machine_data(value, self._source_machine)
        self.current_components = self.update_components()

    @property
    def machine_to_save_to(self) -> str:
        return self.save_load_data.machine_to_save_to

    @machine_to_save_to.setter
    def machine_to_save_to(self, value: str) -> None:
        self.save_load_data.machine_to_save_to = value
        self.change_machine_data(value, self._destination_machine)
        self.current_components = self.update_components()

    @property
    def current_components(self) -> list[str]:
        return self._components

    @current_components.setter
    def current_components(self, value: list[str]) -> None:
        self._components = value
        self.component = self.current_components[0] if self.current_components else ""

    @property
    def component(self) -> str:
        return self.save_load_data.component

    @component.setter
    def component(self, value: str) -> None:
        self.save_load_data.component = value
        self.timestamps = self.fetch_timestamps()

    @property
    def timestamps(self) -> list[str]:
        return self._timestamps

    @timestamps.setter
    def timestamps(self, value: str) -> None:
        self._timestamps = value
        self.timestamp = self.timestamps[0] if self.timestamps else ""

    @property
    def timestamp(self) -> str:
        return self.save_load_data.timestamp

    @timestamp.setter
    def timestamp(self, value: str) -> None:
        self.save_load_data.timestamp = value
        self.save_load_data.files_to_save_dict = self.update_save_files()
        self.files_to_save = self.save_load_data.files_to_save

    @property
    def files_to_save(self) -> set[str]:
        return self.save_load_data.files_to_save

    @files_to_save.setter
    def files_to_save(self, value: set[str]) -> None:
        self.save_load_data.files_to_save = value
        self.can_save_load = self.is_valid_save_load()

        # Remove extra files from the dict
        copied_file_dict = self.save_load_data.files_to_save_dict.copy()
        for component, file_dict in copied_file_dict.items():
            for file_name in list(file_dict.keys()):
                if file_name not in value:
                    del self.save_load_data.files_to_save_dict[component][file_name]

            if not self.save_load_data.files_to_save_dict[component]:
                del self.save_load_data.files_to_save_dict[component]

        self.update_changed_component_output()

    @property
    def is_auto_load_checkpoint_enabled(self) -> bool:
        return self.config_manager.combined_settings["AUTO_LOAD_CHECKPOINT"] == "true"

    @property
    def checkpoint_name(self) -> str:
        return self.config_manager.combined_settings["CHECKPOINT_NAME"]

    def update_changed_component_output(self) -> None:
        """
        Updates the component output based on the user's currently selected settings
        """
        components = self.get_components_to_save_load(set_autosave_files=False)
        if components:
            self.read_current_settings(components)
        else:
            self.changed_component_output.clear()

    @staticmethod
    def read_autosave_text(file_path: Path) -> str:
        """
        Reads the text from the autosave file.
        :param file_path: The file path to read from.
        :return: The text from the autosave file or an empty string if the file doesn't
         exist.
        """
        if file_path.exists():
            return file_path.read_text()
        else:
            return ""

    def read_current_settings(self, components: list[str]) -> None:
        """
        Reads the components autosave files with a list of components and based off of
        the user's selected choices.
        :param components: The components to read the autosave files from.
        """
        # Clear dictionary to prevent old data from being used
        self.changed_component_output.clear()

        for component in components:
            source_component_path = self._source_machine.get_component_folder(component)
            destination_component_path = self._destination_machine.get_component_folder(
                component
            )
            self.changed_component_output[component] = []

            # Fetch files that will be modified
            files = (
                self.files_to_save
                if not self.is_all_components_selected()
                else self.fetch_valid_files(component)
            )
            for file in files:
                # Read text and set it inside the data class
                source_path = source_component_path / file
                source_text = self.read_autosave_text(source_path)

                destination_path = destination_component_path / file
                destination_text = self.read_autosave_text(destination_path)

                file_contents = AutoSaveContent(
                    file, source_path, destination_path, source_text, destination_text
                )

                self.changed_component_output[component].append(file_contents)

    def get_selected_machine_index(self, extra_labels_offset: int = 0) -> int | None:
        """
        Gets the index of the selected machine in the save machines list.
        :return: The index of the selected machine.
        """
        try:
            return (
                self.existing_machines.index(self.selected_machine)
                + extra_labels_offset
            )
        except ValueError:
            logger.error("Selected machine not found")
            return None

    def is_all_components_selected(self) -> bool:
        """
        Checks if all components is equal to the currently selected component.
        :return: A boolean if the component selected is equal to all components.
        """
        return self.component == self.ALL_COMPONENTS

    def load_data(self, data: SaveLoadData) -> None:
        """
        Loads the data from the data class so both save/load can use the same manager
        without having un-updated data.
        :param data: The data inside the SaveLoadData class.
        """
        self.save_load_data = data

    def fetch_common_components_in_machine(self) -> list[str]:
        """
        Fetches the valid components in the machine, this gets only the components that
        both the source directory/machine and machine to save to have in common.
        :return: A list of the components that both the source directory/machine have in
        common with each other.
        """

        common_components = list(
            self._source_machine.components & self._destination_machine.components
        )
        common_components.sort()

        if not common_components:
            return []

        return [self.ALL_COMPONENTS] + common_components

    def fetch_valid_files(self, component: str) -> dict[str, Path]:
        """
        Fetches the valid save files for a component from a source directory/machine.
        :param component: The component to fetch the save files for.
        :return: A set of the valid files found in the source machine for the given
         component.
        """
        if self.timestamp and self.timestamp != self.CURRENT_SAVE:
            timestamp = self.construct_timestamp(self.timestamp)
        else:
            timestamp = ""

        valid_files = self._source_machine.get_filenames_with_stripped_timestamps(
            component, timestamp
        )
        return valid_files

    @staticmethod
    def get_filename_without_timestamp(save_file: Path) -> str:
        """
        Gets the filename with the timestamp stripped from it.

        :param save_file: Path to the file we want to get the name of.
        :return: The modified filename
        """
        filename = save_file.with_suffix(MachineSaveData.AUTOSAVE_FILE_EXTENSION).name
        return filename

    def get_machine_path(self, machine: str, is_autosave: bool = False) -> Path:
        """
        Get the path to the machine's saves folder or autosave folder.
        :param machine: The machine's serial/name to make a path to.
        :param is_autosave: True if the machine's autosave folder is wanted. False if
            the machine's saves folder is wanted.
        :return: The path to the machine's saves or autosave folder.
        """
        component_path = self.constants.get_system_save_folder(machine)
        if is_autosave:
            component_path = component_path / "autosave"
        return component_path

    def get_usb_path(self, machine: str) -> Path:
        """
        Get the path to the machine's saved USB settings.
        :param machine: Machine we are interested in.
        :return: Path to the machine's saved USB settings.
        """
        machine_path = self.get_machine_path(machine)
        return machine_path / "usb"

    def is_valid_save_load(self) -> bool:
        """
        Checks if the user can save or load based on the source directory,
        machine to save to, and whether there are valid components and timestamps.
        :return: A boolean stating whether the user can save or load.
        """
        if (
            self.source_dir
            and self.machine_to_save_to
            and self.current_components
            and self.timestamp
        ):
            return True
        return False

    def set_all_component_save_files(self, all_components: list[str]) -> None:
        """
        Sets the files to save to all possible files in each component.
        :param all_components: A list of all the components to check for save files.
        """
        new_component_file_dict = {}
        for component in all_components:
            new_component_file_dict[component] = self.fetch_valid_files(component)

        self.save_load_data.files_to_save_dict = new_component_file_dict

    def save_autosave_files(self, component: str) -> None:
        """
        Saves the given component's autosave files to the machine the user selected.
        :param component: The component to save.
        """
        files = self._source_machine.get_component_files(component)
        destination_folder = self._destination_machine.get_component_folder(component)
        destination_folder.mkdir(parents=True, exist_ok=True)
        currently_used_folder = self.currently_used_machine.get_component_folder(
            component
        )

        for file in files:
            if file.name in self.files_to_save:
                destination_file = destination_folder / file.name

                logger.info(f"Saved file: {file} -> {destination_file}")
                shutil.copy(file, destination_file)

                # Create a save checkpoint
                manual_save_file = self.get_save_checkpoint_file_path(
                    currently_used_folder / file.name
                )
                shutil.copy(file, manual_save_file)

    def get_save_checkpoint_file_path(self, file: Path) -> Path:
        """
        Get the path to a specific file's save checkpoint file.
        For example /path/to/file.sav -> /path/to/file.sav_cider

        :param file: Path to the file we want to rename.
        :return: Path to the manual save file.
        """
        suffix = f"{MachineSaveData.AUTOSAVE_FILE_EXTENSION}_{self.checkpoint_name}"
        new_file = file.with_suffix(suffix)

        return new_file

    def save_usb_settings(self) -> None:
        """
        Saves the USB settings to the machine the user selected.
        """
        if self.machine_to_save_to == self.CURRENTLY_USED_SETTINGS:
            return

        usb_path = self.get_usb_path(self.machine_to_save_to)

        # Remove existing usb folder if it exists
        if usb_path.exists():
            shutil.rmtree(usb_path)

        usb_path.mkdir()

        for item in UdevRules.UDEV_RULES_PATH.iterdir():
            shutil.copy(item, usb_path / item.name)

        logger.info(f"Saved USB settings to {usb_path}")

    def save_network_settings(self) -> None:
        """
        Saves the network settings to the machine the user selected.
        """
        if self.machine_to_save_to == self.CURRENTLY_USED_SETTINGS:
            return

        ip_settings = self.script_runner.get_ip_address()
        if ip_settings:
            machine_filepath = self.get_machine_path(self.machine_to_save_to)
            ip_settings_path = machine_filepath / "ip_address.txt"
            ip_settings_path.parent.mkdir(parents=True, exist_ok=True)

            ip_settings_path.write_text(ip_settings)
            logger.info(f"Saved IP settings to {ip_settings_path}")

    @staticmethod
    def get_os_version() -> str:
        """
        Gets the OS version from the machine the user selected.
        :return: The OS version of the machine.
        """
        os_version_path = Path("/etc/os-release")
        os_information = os_version_path.read_text()
        return os_information

    def save_os_version(self) -> None:
        """
        Saves the OS version to the machine the user selected.
        """
        if self.machine_to_save_to == self.CURRENTLY_USED_SETTINGS:
            return

        os_version = self.get_os_version()
        if os_version:
            machine_filepath = self.get_machine_path(self.machine_to_save_to)
            os_version_path = machine_filepath / "os-release"

            os_version_path.parent.mkdir(parents=True, exist_ok=True)
            os_version_path.write_text(os_version)
            logger.info(f"Saved OS version to {os_version_path}")

    def save_components(self) -> None:
        """
        Saves multiple components based on their user's choices in save data which holds
        source directories, files to save, etc.
        """
        components = self.get_components_to_save_load()

        for component in components:
            self.save_autosave_files(component)

        self.update_changed_component_output()

    def update_components(self) -> list[str]:
        """
        Updates the components list based on the components that are shared between the
        source directory and machine to save to.
        :return: A list of the components that the source and machine to save to have in
         common.
        """
        shared_components = self.fetch_common_components_in_machine()
        return list(shared_components)

    def create_machine_data(self, machine: str) -> MachineSaveData:
        """
        Get the machine save data for the given machine.
        :param machine: Machine whose save data we want
        :return: The machine data
        """
        machine_data = MachineSaveData()
        self.change_machine_data(machine, machine_data)
        return machine_data

    def change_machine_data(self, machine: str, machine_data: MachineSaveData) -> None:
        machine_data.machine = machine
        machine_data.component_autosave_folders = (
            self.get_component_folders_from_machine(machine)
        )

    def get_component_folders_from_machine(self, machine: str) -> dict[str, Path]:
        """
        Get the autosave folders for each component in the given machine. The
        autosave folder is expected to be the folder that directly stores the
        autosave .sav files.

        If the machine is the currently used settings, it will act as if its components
        are those in IOC_DATA.

        If the machine is actual machine, it will use each components' bind mounts
        as the component folders.

        Since the IOC_DATA folders are generated from the bind mounts, the component
        names for both should come from the folder's parent or grandparent name. The
        component's autosave folder is not always the component's name since
        IOC_DATA and machine saves are stored in different file structures.

        Note that this does not always correlate with the docker service names
         or component group names--it's based purely on the bind mounts.

        :param machine: Machine whose components' autosave folders we want.
        :return: Dict of the autosave bind mount folder names to the paths
        """
        component_folders = {}

        if machine == self.CURRENTLY_USED_SETTINGS:
            # The components in the currently used settings are those that have autosave
            # files in the IOC_DATA folder.
            machine_path = self.constants.IOC_DATA
            for folder in machine_path.iterdir():
                if folder.is_dir():
                    name = folder.name
                    autosave_files = list(
                        folder.rglob(MachineSaveData.AUTOSAVE_FILE_PATTERN)
                    )
                    if not autosave_files:
                        # Use an expected path when no autosave files are found
                        component_folders[name] = folder / "autosave"
                    else:
                        autosave_folder = autosave_files[0].parent
                        component_folders[name] = autosave_folder
        else:
            machine_info = self.yaml_parser.get_machine_info(machine)
            machine_path = self.get_machine_path(machine, is_autosave=True)

            for component in machine_info.nodes.values():
                for component_folder in component.local_autosave_folders:
                    name = component_folder.parent.name
                    component_folder = machine_path / name
                    component_folders[name] = component_folder

        return component_folders

    def update_save_files(self) -> dict[str, dict[str, Path]]:
        """
        Updates the save files based on the valid save files found in the source
        directory.
        :return: A set containing the valid save files (*.sav) found in the source
         directory.
        """
        save_dictionary = {}

        if self.source_dir is not None and self.component:
            save_dictionary[self.component] = self.fetch_valid_files(self.component)

        return save_dictionary

    def fetch_timestamps(self) -> list[str]:
        """
        Fetches the time stamps for a component in the source directory/machine.
        :return: A list of the time stamps found for the given component, or an empty
         list if no timestamps are found.
        """
        timestamps = set()
        if self.component and self.component != self.ALL_COMPONENTS:
            timestamps = self._source_machine.get_timestamps(self.component)

        deconstructed_timestamps = self.deconstruct_timestamps(
            sorted(timestamps, reverse=True)
        )
        if not self.current_components and not deconstructed_timestamps:
            return []

        return [self.CURRENT_SAVE] + deconstructed_timestamps

    @staticmethod
    def construct_timestamp(timestamp: str) -> str | None:
        """
        Makes a time stamp for the given time-stamp in the format:
         July 8, 2024-17:15:06 -> 240708-171506
        :param timestamp: The time-stamp to convert into the format needed for autosave
        files.
        :return: A timestamp that is in the format that is on the autosave files.
        """
        try:
            timestamp_obj = datetime.strptime(timestamp, "%B %d, %Y-%H:%M:%S")
            return timestamp_obj.strftime("%y%m%d-%H%M%S")
        except ValueError:
            # This happens if the timestamp isn't in the correct format, like when
            # 'Current Save' is passed in.
            return None

    @staticmethod
    def deconstruct_timestamps(timestamps: list[str]) -> list[str]:
        """
        Deconstructs the time stamps into a more readable format. For example, it will
        convert:
            240708-171506 -> July 8, 2024-17:15:06
        :param timestamps: A list of time stamps to deconstruct.
        :return: A list of the deconstructed time stamps.
        """
        deconstructed_timestamps = []
        for timestamp in timestamps:
            timestamp_obj = datetime.strptime(timestamp, "%y%m%d-%H%M%S")
            # Format the datetime object into a readable string
            deconstructed_timestamps.append(
                timestamp_obj.strftime("%B %d, %Y-%H:%M:%S")
            )
        return deconstructed_timestamps

    @staticmethod
    def make_path_to_file(
        root_dir: Path, file_name: str, timestamp: str | None = None
    ) -> Path:
        """
        Makes the path to the file with the time stamp.
        :param root_dir: The root directory to the file.
        :param file_name: The name of the file.
        :param timestamp: The time stamp to add to the file.
        :return: The path to the file with the time stamp.
        """
        if timestamp and timestamp != SaveLoadManager.CURRENT_SAVE:
            return root_dir / f"{file_name}_{timestamp}"
        else:
            return root_dir / file_name

    def load_autosave_files(self, component: str) -> None:
        """
        Loads the autosave files from the source directory to the machine to save to.
        :component: The component name in which to load autosave files for.
        """
        if (
            self.timestamp == self.CURRENT_SAVE
            and self.source_dir == self.CURRENTLY_USED_SETTINGS
        ):
            return

        files = self._source_machine.get_component_files(component)
        files_to_save = self.save_load_data.files_to_save_dict.get(component, {})

        destination_path = self._destination_machine.get_component_folder(component)
        if not destination_path:
            raise ValueError(
                f"Component {component} is not in {self._destination_machine.machine}."
            )

        destination_path.mkdir(parents=True, exist_ok=True)
        backup_timestamp = self.make_timestamp()

        for autosave_file in files:
            if autosave_file not in files_to_save.values():
                continue

            stripped_filename = self.get_filename_without_timestamp(autosave_file)
            destination_file = destination_path / stripped_filename

            backup_file = self.make_path_to_file(
                destination_path, stripped_filename, backup_timestamp
            )

            if destination_file.exists():
                logging.info(f"Renamed: {destination_file} -> {backup_file}")
                destination_file.rename(backup_file)

            logger.info(f"Loaded file: {autosave_file} -> {destination_file}")
            shutil.copy(autosave_file, destination_file)

    @staticmethod
    def make_timestamp() -> str:
        """
        Makes a time stamp for the autosave file base on the current time.
        :return: A string representing the time stamp.
        """
        return datetime.now().strftime("%y%m%d-%H%M%S")

    def get_components_to_save_load(self, set_autosave_files: bool = True) -> list[str]:
        """
        Gets all components if all components is selected. Otherwise, returns a list
        with just the selected component.
        :return: A list of the components to save/load.
        """
        valid_components = self.current_components.copy()
        if self.is_all_components_selected():
            valid_components.remove(self.ALL_COMPONENTS)
            if set_autosave_files:
                self.set_all_component_save_files(valid_components)
        elif self.component:
            valid_components = [self.component]
        else:
            return []

        return valid_components

    def load_components(self) -> None:
        """
        Saves multiple components based on their user's choices in save data which holds
        source directories, files to save, etc.
        """
        logger.info(f"Loading autosave files from {self.machine_to_save_to}")
        components = self.get_components_to_save_load()

        for component in components:
            self.load_autosave_files(component)

        self.update_changed_component_output()

    def load_usb_settings(self) -> None:
        """
        Loads the USB settings from the user-selected machine.
        A machine can load its own settings (e.g. to revert to working conditions).
        """
        logger.info(f"Loading usb settings from {self.machine_to_save_to}")
        machine_usb_path = self.get_usb_path(self.machine_to_save_to)
        rule_files = machine_usb_path.iterdir()

        self.script_runner.add_usb_rules(rule_files, UdevRules.UDEV_RULES_PATH)

    def get_sample_pv_for_each_db(self, component: str) -> set[str]:
        """
        Get a sample PV for each unique prefix in each components' autosave files.
        Generally, this should return a PV for each db file that is used
        by the IOC.

        For example, if the autosave files for pxm1 have the following lines:
            DMC01:A.DVAL 0
            DMC01:B.DVAL 1
            DMC02:A.DVAL 2

        This will return {DMC01:A.DVAL, DMC02:A.DVAL}.

        :param component: The component to get the sample PVs for.
        :return: The set of sample PVs for this component.
        """
        unique_prefixes = set()
        sample_pvs = set()

        outputs = self.changed_component_output.get(component)
        if not outputs:
            return set()

        # Sort to get consistent results (and because we want auto_positions first)
        outputs.sort(key=lambda x: x.file_name)
        for output in outputs:
            lines = output.previous_content.split("\n")
            for line in lines:
                field_name, prefix = self._extract_pv_and_prefix_from_autosave_line(
                    line
                )

                invalid_autosave_line = field_name is None or prefix is None
                not_unique_prefix = prefix in unique_prefixes
                if invalid_autosave_line or not_unique_prefix:
                    continue

                sample_pvs.add(field_name)
                unique_prefixes.add(prefix)

        return sample_pvs

    def valid_pv_in_autosave_line(self, line: str) -> bool:
        """
        Checks if the line is a valid PV auto-save line. This means that if the PV
        has a value but is commented out it will return False. Will return
        true if there is a value there, or a search was issued. Meaning that it just
        has no value currently.

        :param line: The auto-save line to check.
        :return: True if the line is a valid PV line, False otherwise.
        """
        # Ignore the file terminator <END>
        min_parts_has_name_and_value = 2
        parts = line.split(maxsplit=1)
        if len(parts) < min_parts_has_name_and_value:
            return False

        if line[0] in self._PV_COMMENT_DELIMS:
            if self._PV_NOT_FOUND_VALUE not in line:
                return False

        return True

    def strip_comment_value_from_autosave_line(self, line: str) -> str:
        """
        Strips the comment character from the start of an auto-save line if it exists.
        :param line: The auto-save line to strip the comment character from.
        :return: The stripped line, or the original line if no comment character was
            found.
        """
        if line[0] in self._PV_COMMENT_DELIMS:
            line = line[1:]

        return line

    def _extract_pv_and_prefix_from_autosave_line(
        self,
        line: str,
    ) -> tuple[str | None, str | None]:
        """
        Extracts the field name and prefix from an autosave line.

        For example:
            - Line: "DMC01:A.DVAL 0"
            - Returns: ("DMC01:A.DVAL", "DMC01")

        :param line: A line from an autosave file.
        :return: The PV name and its prefix. If the line is invalid, this will
            return None for both.
        """
        null_value = (None, None)

        valid_pv_line = self.valid_pv_in_autosave_line(line)
        if not valid_pv_line:
            return null_value

        # Extract the field name from the autosave line, ignoring its value
        parts = self._extract_pv_and_value_from_autosave_line(line)

        field_name = parts[0]

        # For a field name like DMC01:A.DVAL, pv_name is DMC01:A and its
        # prefix is DMC01
        pv_name = field_name.split(".")[0]
        prefix = pv_name.rsplit(":", 1)[0]

        return field_name, prefix

    def _extract_pv_and_value_from_autosave_line(
        self,
        line: str,
    ) -> tuple[str | None, str | None]:
        """
        Extracts the field name and value from an autosave line.
        :param line: The line to extract the field name and value from.
        :return: The field name and value. If the line is invalid, this will return
            None for both.
        """
        null_value = (None, None)

        valid_pv_line = self.valid_pv_in_autosave_line(line)
        if not valid_pv_line:
            return null_value

        line = self.strip_comment_value_from_autosave_line(line)

        # Extract the field name and value from the autosave line
        parts = line.split(maxsplit=1)

        field_name = parts[0]
        value = parts[1].strip()

        if value == self._PV_NOT_FOUND_VALUE:
            value = None

        return field_name, value

    def convert_str_to_epics_array(self, value: str) -> str:
        """
        Converts a regular string to an EPICS array string.

        An EPICS array is the ASCII representation of a string, where each character is
        represented by its Unicode integer value.

        :param value: The string to convert.
        :return: The converted EPICS array string.
        """
        converted_value = [self._EPICS_ARRAY_PREFIX, "{"]
        for char in value:
            converted_value.append(f'"{ord(char)}"')

        converted_value.append("}")

        return " ".join(converted_value)

    def convert_epics_array_to_str(self, value: str) -> str:
        """
        Converts an EPICS array string to a regular string by reading the contents of
        the array and trying to convert the Unicode values to characters.

        An EPICS array is the ASCII representation of a string, where each character is
        represented by its Unicode integer value.

        :param value: The EPICS array string to convert.
        :return: The converted string.
        """
        is_epics_array = value.startswith(self._EPICS_ARRAY_PREFIX)
        if not is_epics_array:
            return value

        pv_value = re.search(rf"{self._EPICS_ARRAY_PREFIX}\s*{{(.+)}}", value)
        if not pv_value:
            logger.error(f"Could not find any data in the pv array: {value}")
            return ""

        array_content = pv_value.group(1)
        unicode_str = array_content.replace('"', "").strip()
        char_codes = unicode_str.split()

        try:
            characters = [chr(int(code)) for code in char_codes]
            return "".join(characters).rstrip("\x00")
        except ValueError as e:
            logger.error(f"Error converting EPICS array to string: {e}")
            return ""

    def get_save_file_path(
        self, component: ComponentType, file_name: str
    ) -> Path | None:
        """
        Gets the source machine's auto-save file path for a given component and file
        name.
        :param component: The component to get the save file for.
        :param file_name: The name of the save file.
        :return: The path to the save file, or None if the file was not found.
        """
        component = component.value
        component_files = self._source_machine.get_component_files(component)
        save_file = next((f for f in component_files if f.name == file_name), None)
        if save_file is None:
            logger.error(f"{file_name} was not found for {component}.")
            return None

        return save_file

    def read_autosave_pv(
        self,
        component: ComponentType,
        file_name: str,
        key: str,
        convert_value_to_str: bool = True,
    ) -> str | None:
        """
        Reads the value of a PV in a specified autosave file for a component.
        :param component: The component to read the autosave file for.
        :param file_name: The name of the autosave file.
        :param key: The PV key to read.
        :param convert_value_to_str: If True and the value is an EPICS array, convert it
            to a string. If False, return the value as is.
        :return: The value of the PV as a string, or None if the key or save was not
            found.
        """
        save_file = self.get_save_file_path(component, file_name)
        if save_file is None:
            return None

        lines = save_file.read_text().splitlines()
        found_indexes = find_text(key, lines)
        if not found_indexes:
            logger.error(f"'{key}' was not found in {save_file}")
            return None

        index = found_indexes[0]
        line = lines[index]

        _, value = self._extract_pv_and_value_from_autosave_line(line)

        if value and convert_value_to_str:
            value = self.convert_epics_array_to_str(value)

        return value

    def set_autosave_pv(
        self,
        component: ComponentType,
        file_name: str,
        key: str,
        value: str | int | float,
        convert_value_to_array: bool = False,
    ) -> None:
        """
        Sets the value of a PV in a specified autosave file for a component.
        :param component: The component to modify the autosave file for.
        :param file_name: The name of the autosave file.
        :param key: The PV key to modify.
        :param value: The new value to set for the PV.
        :param convert_value_to_array: If True and the value is a string, convert it to
            an EPICS array format. If False, use the value as is.
        """
        save_file = self.get_save_file_path(component, file_name)
        if save_file is None:
            return

        lines = save_file.read_text().splitlines()
        found_indexes = find_text(key, lines)
        if not found_indexes:
            logger.error(f"'{key}' was not found in {save_file}")
            return

        if convert_value_to_array and isinstance(value, str):
            value = self.convert_str_to_epics_array(value)

        pv_index = found_indexes[0]
        key = self.strip_comment_value_from_autosave_line(key)

        lines[pv_index] = f"{key} {value}"

        # Need a newline at the end of the file to register the <END> line correctly
        final_content = "\n".join(lines)
        final_content = final_content.rstrip("\n") + "\n"

        save_file.write_text(final_content)

    def get_checkpoint_files(self, component: str) -> set[Path]:
        files = self.currently_used_machine.get_files_with_timestamp(
            component, self.checkpoint_name
        )
        return files


def main():
    config_io = ConfigIO()
    script_runner = ScriptAdapter(config_io)
    operate_machine = OperateMachine(script_runner)
    machine_selector = MachineSelector(operate_machine)
    machine_creator = MachineCreator(machine_selector)
    manager = SaveLoadManager(machine_creator)
    manager.source_dir = "Currently Used Settings"
    manager.machine_to_save_to = "mx-4127"
    manager.selected_component = "All Components"
    manager.save_network_settings()


if __name__ == "__main__":
    main()
