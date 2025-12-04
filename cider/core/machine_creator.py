import logging
from pathlib import Path
from typing import Dict

from cider.core.config_io import ConfigIO
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelectorProtocol
from cider.core.utils.environment_variable_names import EnvironmentVariableNames
from cider.core.utils.event import Event

logger = logging.getLogger(__name__)


class MachineCreator:
    """
    Class for creating a machine config file. It allows the user to:
    - Set a serial number for the config filename
    - Load and view common settings
    - Copy and view settings from another machine
    """

    def __init__(self, machine_selector: MachineSelectorProtocol) -> None:
        self.machine_selector = machine_selector
        self.settings_updated_event = Event()

        self.serial_number = self.config_io.get_current_machine()
        if not self.config_io.current_machine_selected():
            self.machine_selector.select_machine(self.serial_number)

        self.settings: Dict[str, str] = self.config_io.load_config(self.serial_number)

        self.common_settings = self.config_io.load_common_settings()
        self.existing_machines = self.config_io.get_existing_machines()

    @property
    def script_runner(self) -> ScriptAdapter:
        return self.machine_selector.operate_machine.script_adapter

    @property
    def config_io(self) -> ConfigIO:
        return self.script_runner.config_io

    @property
    def combined_settings(self) -> Dict[str, str]:
        settings = self.common_settings.copy()
        settings.update(self.settings)
        return settings

    def load_machine_settings(self, serial_number: str) -> None:
        """
        Get the settings defined for a machine. Common settings are not included.
        :param serial_number: Serial number of the machine we want to read
        :return:
        """
        logger.info(f"Loading settings for {serial_number}")
        self.settings = self.config_io.load_config(serial_number)

    def get_machine_compose_file_path(self, serial_number: str) -> Path:
        """
        Get the path to the current machine's docker compose file. Defaults to the
        serial number as the compose name if the machine is not defined
        (which may not exist).
        :param serial_number: Serial number of the machine whose compose file we want
        :return: Path to the machine's compose file
        """
        compose_file = self.config_io.constants.get_machine_compose_file_path(
            serial_number
        )
        return compose_file

    def evaluate_current_machine_variable(
        self,
        eval_string: str | Path,
    ) -> str:
        """
        Evaluates environment variables for the current machine in a string. If the
         variable is not found, return the string as is.
        :param eval_string: The string to evaluate environment variables in.
        :return:The evaluated string with its environment variables replaced.
        """
        machine_settings = self.combined_settings

        evaluated_string = self.config_io.evaluate_variables(
            eval_string, machine_settings
        )

        return evaluated_string

    @staticmethod
    def find_environment_variables(
        eval_string: str, strip_dollar_sign: bool = False
    ) -> list[str]:
        """
        Finds all environment variables in a string.
        :param eval_string: The string to find environment variables in.
        :param strip_dollar_sign: A boolean indicating whether to strip the dollar sign
         from the environment variable.
        :return: A list of environment variables found in the string.
        """
        variables = ConfigIO.extract_variables(eval_string)
        if not strip_dollar_sign:
            variables = [f"${variable}" for variable in variables]

        return variables

    def save_config(self) -> bool:
        """
        Save the current settings to the serial_number.config.
        """
        if self.settings and self.serial_number:
            logger.info(f"Saving config for {self.serial_number}")
            self.config_io.create_config(self.serial_number, self.settings)

            if self.serial_number not in self.existing_machines:
                logger.info(
                    f"Adding {self.serial_number} to the list of existing machines"
                )
                self.existing_machines.append(self.serial_number)
                self.existing_machines.sort()
                self.settings_updated_event.notify()

            return True
        else:
            message = "Cannot create a config file for the machine because the "
            message_ending = " does not exist"
            if not self.serial_number:
                message += "serial number"
            elif not self.settings:
                message += "settings"
            else:
                message += "serial number and settings"

            message += message_ending
            logger.error(message)

        return False

    def install_machine(self) -> None:
        """
        Set up the system by running initialize_system.sh
        """
        logger.info(f"Installing the machine {self.serial_number}")
        self.script_runner.initialize_system(self.serial_number)

    def set_new_setting_name(
        self, new_setting_name: str, previous_setting_name: str | None = None
    ) -> None:
        """
        Set a new setting name, if a previous setting name is not given it is assumed
        that the setting is new, and it's value will be set to an empty string.
        :param new_setting_name: The new name of the setting.
        :param previous_setting_name: The previous name of the setting if given.
        """
        if previous_setting_name:
            if previous_setting_name in self.settings:
                logger.info(
                    f"Changing setting name "
                    f"'{previous_setting_name}' -> '{new_setting_name}'"
                )
                self.settings[new_setting_name] = self.settings.pop(
                    previous_setting_name
                )
                return
            else:
                logger.info(
                    f"Setting {previous_setting_name} not found in the settings"
                )

        logger.info(f"Adding new setting under the name '{new_setting_name}'")
        self.settings[new_setting_name] = ""

    def set_new_setting_value(self, setting_name: str, setting_value: str) -> bool:
        """
        Set a new setting value. Will remove the setting if the value is the same as
        the default value in the common settings.
        :param setting_name: The name of the setting.
        :param setting_value: The new value of the setting.
        :return: True if the setting was added or changed, False if it was not changed
        """
        default_value = self.common_settings.get(setting_name)
        if setting_value == default_value:
            if setting_name in self.settings:
                del self.settings[setting_name]
                return True
            else:
                return False

        logger.info(f"Setting new value for '{setting_name}': '{setting_value}'")
        self.settings[setting_name] = setting_value

        return True

    def select_machine(self, serial_number: str) -> None:
        """
        Select a machine by its serial number.
        :param serial_number: The serial number of the machine to select.
        """
        self.machine_selector.select_machine(serial_number)
        self.serial_number = serial_number
        self.load_machine_settings(serial_number)

    def add_port_to_addr_list(self, ports: set[str], tab_spacing: int = 4) -> None:
        """
        Adds a port under the key EPICS_CA_SERVER_PORT to the EPICS_CA_ADDR_LIST
        environment variable. This assumes that you are on the machine you want to
        add the port to already.
        :param component: The component to add to the port list
        :param tab_spacing: The amount of spaces to indent the port by.
        """
        tab_indent = " " * tab_spacing
        port_list = self.fetch_current_port_list()

        for port in ports:
            port_index = self.get_port_index(port, port_list)

            if port_index is not None:
                logger.info(
                    f"{port} already found in {EnvironmentVariableNames.PORT_LIST}"
                )
                continue

            logger.info(
                f"Adding port {port.strip()} to {EnvironmentVariableNames.PORT_LIST}"
            )

            new_port = f"{tab_indent}$LINUX_IP:{port}\n"
            port_list.append(new_port)

        new_port_list = "\n".join(port_list)
        self.settings[EnvironmentVariableNames.PORT_LIST] = f"\n{new_port_list}"

    def remove_port_from_addr_list(self, ports: set[str]) -> None:
        """
        Removes a port from the EPICS_CA_ADDR_LIST environment variable.
        :param ports: The port variables to remove.
        """
        for port in ports:
            port_list = self.fetch_current_port_list()

            index = self.get_port_index(port, port_list)
            if index is None:
                logger.info(
                    f"Port {port} not found in {EnvironmentVariableNames.PORT_LIST}"
                )
                continue

            logger.info(
                f"Removing port {port} from {EnvironmentVariableNames.PORT_LIST}"
            )
            port_list.pop(index)
            new_port_list = "\n".join(port_list)
            self.settings[EnvironmentVariableNames.PORT_LIST] = f"\n{new_port_list}"

    def fetch_current_port_list(self) -> list[str]:
        """
        Fetches the current machine's EPICS_CA_ADDR_LIST environment variable.
        :return: A list of ports in the EPICS_CA_ADDR_LIST environment variable.
        """
        return [
            port
            for port in self.settings.get(EnvironmentVariableNames.PORT_LIST, "").split(
                "\n"
            )
            if port
        ]

    @staticmethod
    def get_port_index(target_port: str, ports: list[str]) -> int | None:
        """
        Finds the target port in a list of server ports. Will return the index of the
        found port, or None if the target port wasn't found.
        :param target_port: The target port to be removed.
        :param ports: The port to search for.
        :return: The index of the port or None if the target port wasn't found.
        """
        for index, port in enumerate(ports):
            if f":{target_port}" in port:
                return index
        return None
