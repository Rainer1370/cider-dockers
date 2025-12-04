import argparse
import logging
import re
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import NamedTuple, Tuple

import pyudev

from cider.core.config_io import ConfigIO
from cider.core.script_adapter import ScriptAdapter

logger = logging.getLogger(__name__)


@dataclass
class USBMetaData:
    port_number: str = ""
    symbolic_link: str = ""
    subsystem: str = ""
    vendor_id: str = ""
    id_serial: str = ""
    id_serial_short: str = ""
    model_id: str = ""
    model_id_database: str = ""
    dev_path: str = ""
    dev_name: str = ""

    def get_serial(self, is_label: bool = False) -> str:
        """
        Gets the id_serial_short from the data-class however if this doesn't exist it
        will use backup.
        :param is_label: A boolean stating whether to append extra information about the
         serial number's validity.
        :return: The serial number.
        """
        serial = self.id_serial_short
        if not serial:
            serial = self.id_serial

            if not is_label:
                serial += " (Not a valid serial for a rule)"

        return serial

    def to_list(self) -> list[str]:
        """
        This gets all the attributes of the class and puts into the right order for it
        to be displayed next to it's corresponding label. Will also use a back-up serial
        if a valid isn't found.
        :return: A list of strings that hold the data for the USB device that was
         fetched.
        """
        return [
            self.dev_name,
            self.dev_path,
            self.get_serial(),
            self.model_id,
            self.model_id_database,
            self.subsystem,
            self.symbolic_link,
            self.vendor_id,
        ]


class UnknownUSB(str, Enum):
    MODEL = "Unknown Model"
    VENDOR = "Unknown Vendor"
    UNKNOWN_USB_INFORMATION = "???"

    def __str__(self):
        return self.value


class USBInfoNames(str, Enum):
    DEV_NAME = "DEVNAME"
    DEV_PATH = "DEVPATH"
    SUBSYSTEM = "SUBSYSTEM"
    ID_SERIAL_SHORT = "ID_SERIAL_SHORT"
    ID_SERIAL = "ID_SERIAL"
    ID_VENDOR_ID = "ID_VENDOR_ID"
    ID_MODEL_ID = "ID_MODEL_ID"
    ID_VENDOR_ENC = "ID_VENDOR_ENC"
    ID_VENDOR_FROM_DATABASE = "ID_VENDOR_FROM_DATABASE"
    ID_MODEL_ENC = "ID_MODEL_ENC"
    ID_MODEL_FROM_DATABASE = "ID_MODEL_FROM_DATABASE"

    def __str__(self):
        return self.value


udev_item_struct = NamedTuple(
    "udev_item_struct", [("formatted_name", str), ("port", str)]
)


class UdevRules:
    """
    Generate an udev rule called <NAME>.rules from the USB device on
    /dev/ttyUSB<USB PORT>. Can also use the device name bus, however it is less stable.
    You can also generate an alias for the USB device to show up in /dev,
    when given the proper information.
    """

    UDEV_RULES_PATH = Path("/etc/udev/rules.d")

    def __init__(
        self,
        rules_filename: str = "",
        usb_port: str = "",
        will_not_generate_rule_file: bool = False,
        usb_alias: str = "",
        include_serial_id_in_rules: bool = True,
    ) -> None:
        """
        Sets the Initial Values needed by Udev Rules, they get defaulted as they are
        used by the GUI which will set them dynamically
        :param rules_filename: The name of the rules file to be generated
        :param usb_port: The usb port of the device to create a rule for
        :param will_not_generate_rule_file: Whether it will generate a rule or not
        :param usb_alias: The symlink that you want to create in /dev
        """
        self.context = pyudev.Context()

        self._rules_filename = rules_filename
        self.will_not_generate_file = will_not_generate_rule_file
        self.usb_alias = usb_alias
        self.include_serial_id_in_rules = include_serial_id_in_rules

        self.file_path = self._make_file_path()

        self.output = ""

        self.usb_devices: dict[str, USBMetaData] = {}
        self.set_usb_devices()

        self.selected_usb = self.make_given_usb_data(usb_port)

    @property
    def rules_filename(self) -> str:
        return self._rules_filename

    @rules_filename.setter
    def rules_filename(self, value: str):
        self._rules_filename = value
        self.file_path = self._make_file_path()

    @property
    def usb_port(self) -> str:
        return self.selected_usb.port_number

    def make_given_usb_data(self, usb_port: str) -> USBMetaData:
        """
        Makes the USB data for the given USB port or an empty USBMetaData object if
        the port is none is provided.
        :param usb_port: The USB port to make the data for
        :return: The USB data for the given USB port
        """
        usb_meta = USBMetaData()
        if usb_port:
            usb_path = self.make_usb_file_path(usb_port)
            usb_meta = self.get_usb_properties(usb_path)

        return usb_meta

    def set_selected_usb(self, formatted_name: str) -> None:
        """
        Sets the selected USB device to the given USB port.
        :param formatted_name: The USBs formatted name to search for in our dictionary
         of USB devices
        """
        self.selected_usb = self.usb_devices[formatted_name]

    def get_all_usb_from_system(self, subsystem: str) -> dict[str, USBMetaData]:
        """
        Gets all the usb devices from a system of a given subsystem.
        :param subsystem: The subsystem of the usb devices that we will be finding
        :return: A list of item names and their associated paths
        """
        devices = self.context.list_devices(subsystem=subsystem)

        final_devices = {}
        for device in devices:
            device_info = dict(device.properties)
            dev_name = device_info.get(USBInfoNames.DEV_NAME, "")
            dev_name_path = Path(dev_name)
            if dev_name:
                if subsystem == "tty" and "ttyUSB" not in dev_name:
                    continue

                formatted_name = self.construct_formatted_name(
                    device_info, dev_name_path.stem
                )
                final_devices[formatted_name] = self.get_usb_properties(dev_name_path)

        return final_devices

    @staticmethod
    def strip_port_number(port_path: Path) -> str:
        """
        Strips the port number from the port name
        :param port_path: The path to the port to strip the number from
        :return: The port number
        """
        if "tty" in port_path.name:
            return port_path.stem
        else:
            return f"{port_path.parent.stem}/{port_path.stem}"

    def get_usb_properties(self, port_path: Path) -> USBMetaData:
        """
        Reads the USB properties from the given port path, and creates a USBMetaData
        dataclass.
        :param port_path: The path to the port to get the USB properties from.
        :return: A dataclass containing the USB properties.
        """
        try:
            device = pyudev.Devices.from_device_file(self.context, port_path)
        except pyudev.DeviceNotFoundError:
            return USBMetaData()

        device_properties = dict(device.properties)

        usb_meta = USBMetaData()
        usb_meta.port_number = self.strip_port_number(port_path)
        usb_meta.symbolic_link = self.get_sym_link(device)
        usb_meta.subsystem = device_properties.get(USBInfoNames.SUBSYSTEM, "")
        usb_meta.vendor_id = device_properties.get(USBInfoNames.ID_VENDOR_ID, "")

        usb_meta.id_serial_short = device_properties.get(
            USBInfoNames.ID_SERIAL_SHORT, ""
        )
        usb_meta.id_serial = device_properties.get(USBInfoNames.ID_SERIAL)

        usb_meta.model_id = device_properties.get(USBInfoNames.ID_MODEL_ID, "")
        usb_meta.model_id_database = device_properties.get(
            USBInfoNames.ID_MODEL_FROM_DATABASE, ""
        )
        usb_meta.dev_path = device_properties.get(USBInfoNames.DEV_PATH, "")
        usb_meta.dev_name = device_properties.get(USBInfoNames.DEV_NAME, "")

        return usb_meta

    def update_usb(self, properties: USBMetaData) -> None:
        """
        Updates the selected usb with the most up-to-date information.
        :param properties: The usb properties used to identify the selected usb in the
         dictionary of all USBs.
        """
        for usb_name, usb_properties in self.usb_devices.items():
            if usb_properties == properties:
                dev_name_path = Path(properties.dev_name)

                new_properties = self.get_usb_properties(dev_name_path)

                self.selected_usb = new_properties
                self.usb_devices[usb_name] = new_properties
                return

    @staticmethod
    def make_usb_file_path(usb_port: str) -> Path:
        """
        Makes the file path for the usb port on either ttyUSB or on the usb bus.
        :param usb_port: The usb port in which the USB is located at.
        :return: The path to the usb port whether it's in on the bus or in ttyUSB.
        """
        if "tty" in usb_port:
            file_path = Path(f"/dev/{usb_port}")
        else:
            file_path = Path(f"/dev/bus/usb/{usb_port}")

        return file_path

    @staticmethod
    def get_sym_link(device: pyudev.Device) -> str:
        """
        Gets the symbolic links and joins them into a string with a comma separating
        each item
        :param device: A USB device to check for symlinks
        :return: The symbolic links joined by commas.
        """
        symbolic_links = device.device_links
        return ", ".join(symbolic_links)

    @staticmethod
    def construct_formatted_name(device_info: dict[str, str], dev_name: str) -> str:
        """
        Constructs a formatted device name based off the information found within the
         usb properties
        :param device_info: A dictionary which holds the device info.
        :param dev_name: The stem of the dev_name which will be used for getting the
         path to the usb
        :return: A udev item_struct which a container for both the device information
         and the dev_name path
        """
        vendor_id = device_info.get(
            USBInfoNames.ID_VENDOR_ID, UnknownUSB.UNKNOWN_USB_INFORMATION
        )
        model_id = device_info.get(
            USBInfoNames.ID_MODEL_ID, UnknownUSB.UNKNOWN_USB_INFORMATION
        )

        backup_vendor = device_info.get(USBInfoNames.ID_VENDOR_ENC, UnknownUSB.VENDOR)
        vendor_from_database = device_info.get(
            USBInfoNames.ID_VENDOR_FROM_DATABASE, backup_vendor
        )

        backup_model = device_info.get(USBInfoNames.ID_MODEL_ENC, UnknownUSB.MODEL)
        model_from_database = device_info.get(
            USBInfoNames.ID_MODEL_FROM_DATABASE, backup_model
        )

        if "tty" in dev_name:
            formatted_device_info = f"ttyUSB ({dev_name}): "
        else:
            formatted_device_info = f"USB-BUS ({dev_name}): "

        formatted_device_info += (
            f"{vendor_id}:{model_id} {vendor_from_database} {model_from_database}"
        )
        return formatted_device_info

    def set_usb_devices(self) -> None:
        """
        Get the USB devices connected to the computer.
        :return: A list of USB devices connected to the computer.
        """
        all_usb_devices = {}
        all_usb_devices.update(self.get_all_usb_from_system("tty"))
        all_usb_devices.update(self.get_all_usb_from_system("usb"))
        self.usb_devices = all_usb_devices

    def clear(self) -> None:
        """
        Clears the output of the class for subsequent rule generation
        """
        self.output = ""

    def _make_file_path(self) -> Path:
        """
        Makes the file path to the usb rules output to check that the rule was
        successfully created at the end of the process
        :return: The Path to the location of the rule after the process runs
        """
        if self.rules_filename is None:
            return Path("")

        file_path = self.UDEV_RULES_PATH / self.rules_filename
        if ".rules" not in file_path.name:
            file_path = file_path.with_suffix(".rules")

        return file_path

    def _get_usb_info(self) -> Tuple[str, str, str] | None:
        """
        Extracts the USB device information using pyudev (udevadm lib).
        This information is used to generate the udev rules. We extract the data
        only on the path that is provided by the user.
        :return: The subsystem, vendor_id, and serial_number of the USB device provided.
        """

        if self.selected_usb is None:
            return None

        path = self.make_usb_file_path(self.usb_port)
        if not path.exists():
            message = (
                f"USB {self.usb_port} is not connected. Please connect the USB device."
            )
            logger.error(message)
            self.output += message + "\n"

            return None

        if not self.selected_usb:
            message = "A USB is not selected. Please connect a USB device."
            logger.error(message)
            self.output += message + "\n"
            return None

        if not self.selected_usb.id_serial_short:
            logger.error(
                "ID_SERIAL_SHORT not found in device properties... Continuing..."
            )
            self.output += (
                "ID_SERIAL_SHORT not found in device properties... Continuing...\n"
            )

        return (
            self.selected_usb.subsystem,
            self.selected_usb.vendor_id,
            self.selected_usb.id_serial_short,
        )

    def fetch_usb_rules(self) -> list[str]:
        """
        Gets the usb rules in the udev rules path (/etc/udev/rules.d/...)
        :return: A list of the file names of the rules found in the rules path
        """
        usb_rules = [rule.name for rule in self.UDEV_RULES_PATH.glob("*.rules")]
        return sorted(usb_rules)

    def find_matching_usb(
        self, subsystem: str, attributes: list[str]
    ) -> dict[str, list[str]]:
        """
        Looks through the detected usb devices and finds a matching usb based off of the
        attribute/properties given.
        :param subsystem: The subsystem of the usb.
        :param attributes: The attributes to match to a usb.
        :return: A dictionary with the format:
            {
                USB_NAME: List of USB_DATA
                ...
            }
        """
        matching_usb = {}
        for usb_name, usb_info in self.usb_devices.items():
            if subsystem == usb_info.subsystem:
                if all(
                    self.parse_attribute(attribute) in usb_info.__dict__.values()
                    for attribute in attributes
                ):
                    matching_usb[
                        usb_info.get_serial(is_label=True)
                    ] = usb_info.to_list()

        return matching_usb

    @staticmethod
    def parse_attribute(attribute: str) -> str:
        """
        Strips the attribute string for just the value.
            Example:
                ATTRS{serial}=="1502" -> 1502
        :param attribute: The attribute to strip.
        :return: The stripped attribute.
        """
        return attribute.split("==")[1].strip('"')

    def find_usb_from_rule(self, rule_name: str) -> dict[str, list[str]]:
        """
        Finds any connected USBs that match the USB in the given rule.
        :param rule_name: The rule name in which to read for information on connected
         USBs that match.
        :return: A dictionary that holds the name of the USB and it's properties.
         This has the format:
                {
                    USB_NAME: List of USB Properties
                    ...
                }
        """
        rule_path = self.UDEV_RULES_PATH / rule_name

        found_usb = {}

        if rule_path.exists():
            with open(rule_path, "r") as rule_file:
                for line in rule_file:
                    # Captures the value of the SUBSYSTEM
                    subsystem = re.search(r"SUBSYSTEMS?==\"([^\"]+)", line)
                    if subsystem:
                        subsystem = subsystem.group(1)
                        # Finds all attribute parameters
                        attributes = re.findall(r"ATTRS[^,]+", line)
                        usb = self.find_matching_usb(subsystem, attributes)
                        found_usb.update(usb)

        return found_usb

    def _construct_rules(self) -> str | None:
        """
        Constructs the udev rules based on the USB device information. Which will
        dynamically generate the udev rules based on what device information is
        available.
        :return: The text/str representation of the udev rules.
        """
        result = self._get_usb_info()
        if not result:
            return None
        else:
            subsystem, vendor_id, serial_number = result

        user_msg = f"Generating a udev rule for {self.rules_filename}"

        if serial_number:
            user_msg += f" with serial '{serial_number}'"

        path = self.selected_usb.dev_name
        user_msg += f" on {path}"

        logger.info(user_msg)
        self.output += user_msg + "\n"

        rules = f'SUBSYSTEM=="{subsystem}"'
        if vendor_id:
            rules += f', ATTRS{{idVendor}}=="{vendor_id}"'
        if serial_number:
            if self.include_serial_id_in_rules:
                rules += f', ATTRS{{serial}}=="{serial_number}"'
        else:
            rules = f"# ID_SERIAL_SHORT not found in device properties\n" f"{rules}"

        rules += ', GROUP="sigray"'

        if self.usb_alias:
            rules += f', SYMLINK+="{self.usb_alias}"'

        return rules

    def generate_rules(self) -> str:
        """
        Generates udev rules based on the USB device information extracted using
        pyudev (udevadm lib), and writes them to a file, in '/etc/udev/rules.d/'.

        * If the usb is not found on ttyUSB{usb_port} then use_device_name parameter
        needs to be true.
        """
        if not self.rules_filename or not self.usb_port:
            self.output = "Please fill in all the required fields."
            if not self.rules_filename:
                logger.error("Filename is required.")
                self.output += "\nFilename is required."
            if not self.usb_port:
                logger.error("A valid port number is required.")
                self.output += "\nPort number is required."

            return self.output
        new_rules = self._construct_rules()
        if not new_rules:
            return self.output

        if not self.will_not_generate_file:
            tmp_file = Path(self.rules_filename).resolve()
            if ".rules" not in self.rules_filename:
                tmp_file = tmp_file.with_suffix(".rules")

            with open(tmp_file, "w") as f:
                f.write(new_rules)
                f.write("\n")

            dest = self.file_path.parent

            config_io = ConfigIO()
            script_runner = ScriptAdapter(config_io)
            script_runner.add_usb_rules(tmp_file, dest)
            time.sleep(0.5)

            tmp_file.unlink()

        logger.info(f"\nNew Rules:\n{new_rules}")
        self.output += f"\nNew Rules:\n{new_rules}\n"

        # Final test checks
        if not self.will_not_generate_file:
            if not self.file_path.exists():
                message = (
                    f"{self.rules_filename} was not generated. Please reconnect "
                    f"the USB device or reboot the computer."
                )
                logger.error(message)
                self.output += message + "\n"
                return self.output

            if self.usb_alias and not Path(f"/dev/{self.usb_alias}").exists():
                message = (
                    f"Failed to link {self.rules_filename} to /dev/{self.usb_alias}"
                )
                logger.error(message)
                self.output += message + "\n"
                return self.output

        self.update_usb(self.selected_usb)

        return self.output

    @staticmethod
    def get_arguments() -> argparse.Namespace:
        parser = argparse.ArgumentParser(description=UdevRules.__doc__)
        parser.add_argument("RULES_FILENAME", help="Name of the udev rule file")
        parser.add_argument("USB_PORT", help="USB port number or device name")
        parser.add_argument(
            "-t", "--test", action="store_true", help="Run in test mode"
        )
        parser.add_argument(
            "-b",
            "--bus",
            action="store_true",
            help="Get the device information using the dev name instead, "
            "with USB_PORT being treated as"
            "<BUS NUM>/<DEVICE NUM> from lsusb",
        )
        parser.add_argument(
            "-a",
            "--alias",
            help="Generate the udev rule file with an alias so it shows up in /dev",
        )

        return parser.parse_args()


def main():
    udev = UdevRules(
        rules_filename="text.rules",
        will_not_generate_rule_file=True,
        usb_port="002/001",
    )

    print(udev.fetch_usb_rules())
    print(udev.find_usb_from_rule("test.rules"))


if __name__ == "__main__":
    main()
