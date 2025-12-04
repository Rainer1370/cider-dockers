import logging
import os
import re
from pathlib import Path
from typing import Any, Dict, List

from dotenv import dotenv_values, set_key

from cider.core.constants import BasePathConstants, PathConstants
from cider.core.version_constants.base_version_constants import VersionConstants

logger = logging.getLogger(__name__)


class ConfigIO:
    """
    Class for reading settings from and writing settings to a machine config file,
    which is an environment file containing environment variable definitions.
    """

    _ignored_config_directories = ["/dist/", "/tests/"]

    def __init__(self, constants: BasePathConstants | None = None) -> None:
        if not constants:
            constants = PathConstants()

        self.constants = constants

    def get_existing_config_files(self, root_path: Path | None = None) -> List[Path]:
        """
        Get all existing machine config files that aren't in the ignored directories.
        :param root_path: The root path to search for config files. If None, the
            constants CIDER root path will be used.
        :return: A list of paths to all existing machine config files in the repo.
        """
        if not root_path:
            root_path = self.constants._cider_root

        machines = [
            file
            for file in root_path.rglob(f"*{self.constants.MACHINE_SETTINGS_EXTENSION}")
            if all(
                ignored_dir not in str(file)
                for ignored_dir in self._ignored_config_directories
            )
            and not file.is_symlink()
        ]

        base_environment = self.constants.COMMON_SETTINGS_FILE
        if base_environment in machines:
            # Remove the base environment from the list of machines as it's not a
            # machine
            machines.remove(base_environment)
        return machines

    def get_existing_machines(self) -> List[str]:
        """
        Get a list of existing machines.
        :return: List of sorted existing machine names.
        """
        config_files = self.get_existing_config_files()

        machine_names = [
            self.constants.get_machine_name_from_path(file) for file in config_files
        ]
        machine_names.sort()

        return machine_names

    def load_common_settings(self) -> Dict[str, str]:
        common_settings = dotenv_values(self.constants.COMMON_SETTINGS_FILE)
        return common_settings

    def get_config_filename(self, serial_number: str) -> str:
        """
        Get a specific machine's config file.

        :param serial_number: Serial number of the machine we're interested in
        :return: The config filename of the specified machine. Example: mx-4127.config
        """
        return f"{serial_number}{self.constants.MACHINE_SETTINGS_EXTENSION}"

    def get_config_filepath(self, serial_number: str | None = None) -> Path:
        """
        Get the absolute path of a specific machine's config file. This will return a
        path even if the file does not actually exists.

        :param serial_number: Serial number of the machine we're interested in. If this
            is None, the common settings file will be returned.
        :return: Absolute path to the machine's config file.
        """
        if serial_number is None:
            return self.constants.COMMON_SETTINGS_FILE

        return self.constants.get_config_file_path(serial_number)

    def load_config(
        self, serial_number: str, config_path: Path | None = None
    ) -> Dict[str, str]:
        """
        Get the config settings for a specific machine.
        :param serial_number: Serial number of the machine we want to load
        :param config_path: An optional path to the config file. If provided, this
            will be used instead of looking up the path based on the serial number.
        :return: A dictionary of the machine's settings
        """
        if config_path is None:
            config_path = self.get_config_filepath(serial_number)

        settings = dotenv_values(config_path)

        if settings is None:
            logger.error(f"Cannot load configs for {config_path}.")

        return settings

    def create_config(self, serial_number: str, settings: Dict[str, str]) -> None:
        """
        Create a config file for a machine. If the file exists, its existing settings
        will be cleared first.

        :param serial_number: Serial number of the machine whose config file we are
            creating. Will be used as the filename
        :param settings: Settings we want the machine to have
        """
        filepath = self.get_config_filepath(serial_number)

        # Clear the file if it exists
        try:
            open(filepath, "w").close()
        except OSError:
            filepath.parent.mkdir(parents=True, exist_ok=True)
            filepath.touch()

        for key, value in settings.items():
            set_key(filepath, key, value)

        # Opens the written config file and replaces single quotes with double quotes
        with open(filepath, "r+") as f:
            content = f.read()
            content = content.replace("'", '"')
            f.seek(0, 0)
            f.write(content)

    def current_machine_selected(self) -> bool:
        """
        Check if a machine is currently selected.
        :return: True if a machine is selected, False otherwise.
        """
        return (
            self.constants.SELECTED_MACHINE_CONFIG_FILE.is_symlink()
            and self.constants.SELECTED_MACHINE_CONFIG_FILE.exists()
        )

    def get_current_machine(self) -> str:
        """
        Get the serial number of the currently selected machine. This is also the
        machine's config filename.
        :return: Serial number of the currently selected machine. Empty string if no
            machine is selected.
        """
        if self.current_machine_selected():
            relative_target = self.constants.SELECTED_MACHINE_CONFIG_FILE.readlink()
            config_file = (
                self.constants.SELECTED_MACHINE_CONFIG_FILE.parent / relative_target
            ).resolve()

            machine_name = self.constants.get_machine_name_from_path(config_file)

            return machine_name

        return self.constants.DEFAULT_MACHINE

    def get_last_occurrence_of_variable_name(
        self, name: str, serial_number: str | None = None
    ) -> str:
        """
        Get the last occurrence of a variable name in the config file.
        :param name: Name of the variable we want to find. This can also be a partial
            variable name.
        :param serial_number: Serial number of the machine we want to search in. If
                None, the common settings file will be searched.
        :return: The last occurrence of the variable name
        """
        config_file = self.get_config_filepath(serial_number)

        lines = config_file.read_text().splitlines()
        for line in reversed(lines):
            key = line.split("=")[0]
            if name in key:
                return line

        return ""

    def add_setting_after_key(
        self,
        new_key: str,
        new_value: str,
        key_to_add_after: str,
        serial_number: str | None = None,
    ) -> None:
        """
        Adds a new setting to the config file after the last occurrence of a key.
        For example, to add a new setting after the last occurrence of "*_PORT"
        :param new_key: Key of the setting to add
        :param new_value: Value of the setting to add
        :param key_to_add_after: Name of the key we want to add our new settings after.
        :param serial_number: Serial number of the machine we want to add the setting
            to. If None, the common settings file will be updated.
        """
        config_file = self.get_config_filepath(serial_number)

        lines = config_file.read_text().splitlines()
        for i, line in enumerate(lines):
            line_key = line.split("=")[0].strip()
            if key_to_add_after == line_key:
                setting_string = f"{new_key}={new_value}"
                lines.insert(i + 1, setting_string)
                break

        content_string = "\n".join(lines)
        config_file.write_text(content_string)

    def remove_setting(self, key: str, serial_number: str | None = None) -> None:
        """
        Remove a setting from the config file.
        :param key: Key of the setting to remove
        :param serial_number: Serial number of the machine we want to remove the
        setting from. If None, the common settings file will be updated.
        """
        config_file = self.get_config_filepath(serial_number)

        lines = config_file.read_text().splitlines()
        for i, line in enumerate(lines):
            line_key = line.split("=")[0].strip()
            if key == line_key:
                lines.pop(i)
                break

        content_string = "\n".join(lines)
        config_file.write_text(content_string)

    def get_machine_environment(
        self, machine_serial: str, version_constants: VersionConstants | None = None
    ) -> dict[str, str]:
        """
        Gets a machine's environment by loading the common settings and the
        machine's specific settings. This doesn't evaluate or change any variables or
        values in the environment.
        :param version_constants: A VersionConstants object to use for getting the
        config
        :param machine_serial: The serial number of the machine.
        :return: The environment of the machine.
        """
        if version_constants is not None:
            config_file = version_constants.get_config_file_path(machine_serial)
            common_settings_file = version_constants.common_settings_file
        else:
            config_file = self.constants.get_config_file_path(machine_serial)
            common_settings_file = self.constants.COMMON_SETTINGS_FILE

        environment = {}
        environment.update(os.environ)
        environment.update(dotenv_values(common_settings_file))
        environment.update(dotenv_values(config_file))

        environment[self.constants.CIDER_REPO_ENV_VAR] = self.evaluate_variables(
            f"${self.constants.CIDER_REPO_ENV_VAR}", environment
        )

        return environment

    def evaluate_variables(
        self, evaluation_text: str | Path, machine_settings: dict[str, str]
    ) -> str:
        """
        Evaluates the given text and replaces any environment variables with their
        values found in the given machine settings.
        :param evaluation_text: The text or path to look for environment variables in
         and evaluate.
        :param machine_settings: A dictionary of machine environment variables to look
         for environment variables.
        :return: The evaluated text with its environment variables replaced.
        """
        if isinstance(evaluation_text, Path):
            evaluation_text = str(evaluation_text)

        evaluated_path = evaluation_text.replace(
            f"${self.constants.CIDER_REPO_ENV_VAR}", str(self.constants._cider_root)
        )

        # Matches all environment variables (e.g. $MACHINE) in the string
        environment_variables = re.findall(r"(\\?\$+[^ /.:]+)", str(evaluated_path))
        for variable in environment_variables:
            stripped_variables = self.extract_variables(variable)
            for stripped_variable in stripped_variables:
                if stripped_variable in machine_settings:
                    found_variable = machine_settings[stripped_variable]
                    # Recursively evaluate variable, if needed.
                    if "$" in found_variable:
                        found_variable = str(
                            self.evaluate_variables(found_variable, machine_settings)
                        )

                    evaluated_path = evaluated_path.replace(variable, found_variable)

        return evaluated_path

    @staticmethod
    def extract_variables(text: str) -> list[str]:
        """
        Extracts all environment variable names from a given string.
        This should be able to handle cases such as:
            - $variable -> variable
            - ${variable} -> variable

        :param text: The string to extract variables from.
        :return: A list of variable names found in the string.
        """
        pattern = r"\$(?:{(?P<braced>[^}]+)}|(?P<bare>[A-Za-z_][A-Za-z0-9_]*))"
        return [
            m.group("braced") or m.group("bare") for m in re.finditer(pattern, text)
        ]

    def get_evaluated_key_from_machine(
        self,
        machine_serial: str,
        key: str,
        default_value: str | None = "",
        version_constants: VersionConstants | None = None,
    ) -> str | Any:
        """
        Gets the value of a specific key from the machine's config file.
        :param machine_serial: The serial number of the machine.
        :param key: The key to get the value for.
        :param default_value: The default value to return if the key doesn't exist.
        :param version_constants:
        :return: The value of the key or the default value if the key doesn't exist.
        """
        machine_environment = self.get_machine_environment(
            machine_serial, version_constants
        )
        value = machine_environment.get(key)
        if value is None:
            return default_value

        return self.evaluate_variables(value, machine_environment)

    def set_key_in_config(
        self, machine: str, key: str, value: str, config_path: Path | None = None
    ) -> None:
        """
        Set a key in the config file to the given value.
        :param config_path:
        :param machine: The machine serial number to set the key for.
        :param key: The key to set in the config file.
        :param value: The value to set the key to.
        """
        if config_path is None:
            config_path = self.constants.get_config_file_path(machine)

        if not config_path.exists():
            logger.error(f"Config file {config_path} does not exist.")
            return

        set_key(config_path, key, value)

    def get_key_in_config(
        self,
        machine: str,
        key: str,
        default: Any | None = None,
        config_path: Path | None = None,
    ) -> Any | None:
        """
        Get a key in the config file.
        :param machine: The machine to get the config file for.
        :param key: The key to get from the config file.
        :param default: The default value to return if the key is not found.
        :param config_path: An optional path to the config file. If provided, this
            will be used instead of looking up the path based on the machine serial.
        :return: The value of the key in the config file.
        """
        config = self.load_config(machine, config_path=config_path)
        return config.get(key, default)

    def remove_key_from_config(self, machine: str, key: str) -> None:
        """
        Remove a key from the config file.
        :param machine: The machine to remove the key from.
        :param key: The key to remove from the config file.
        """
        config_path = self.constants.get_config_file_path(machine)

        if not config_path.exists():
            logger.error(f"Config file {config_path} does not exist.")
            return

        with open(config_path, "r+") as f:
            lines = f.readlines()
            f.seek(0)
            for line in lines:
                if f"{key}=" in line:
                    continue
                f.write(line)
            f.truncate()
