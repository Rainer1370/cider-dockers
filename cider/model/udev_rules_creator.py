from cider.core.udev_rules import UdevRules, USBMetaData, logger


class UdevRulesCreatorModel:
    """
    Model for the UdevRulesCreatorModel it handles executing the logic/scripts
    with the relevant data and returning it for use in the GUI.
    """

    def __init__(self) -> None:
        self.udev_rules = UdevRules()
        self.usb_rules: list[str] = []
        self.load_usb_rules()

        # Needs to initialize the usb information as it won't as the rest of the calls
        # are in the selected_port_number_setter
        if len(self.usb_devices) > 1:
            self.selected_usb_device = self.usb_devices[0]
            self.udev_rules.set_selected_usb(self.usb_devices[0])

    @property
    def filename(self) -> str:
        return self.udev_rules.rules_filename

    @filename.setter
    def filename(self, value: str):
        self.udev_rules.rules_filename = value

    @property
    def selected_usb_device_info(self) -> list[str]:
        return self.udev_rules.selected_usb.to_list()

    @property
    def selected_usb_device(self) -> USBMetaData:
        return self.udev_rules.selected_usb

    @selected_usb_device.setter
    def selected_usb_device(self, usb_name: str) -> None:
        self.udev_rules.set_selected_usb(usb_name)

    @property
    def usb_devices(self) -> list[str]:
        return sorted(self.udev_rules.usb_devices.keys())

    @property
    def usb_alias(self) -> str:
        return self.udev_rules.usb_alias

    @usb_alias.setter
    def usb_alias(self, value: str):
        self.udev_rules.usb_alias = value

    @property
    def will_generate_rule_file(self) -> bool:
        return self.udev_rules.will_not_generate_file

    @will_generate_rule_file.setter
    def will_generate_rule_file(self, value: bool):
        self.udev_rules.will_not_generate_file = value

    @property
    def include_serial_in_rules(self) -> bool:
        return self.udev_rules.include_serial_id_in_rules

    @include_serial_in_rules.setter
    def include_serial_in_rules(self, value: bool):
        self.udev_rules.include_serial_id_in_rules = value
        logger.info(
            f"User selected to include serial id in output: "
            f"{self.udev_rules.include_serial_id_in_rules}"
        )

    def load_usb_rules(self) -> None:
        """
        Gets already created usb rules in /etc/udev/rules.d/
        """
        self.usb_rules = self.udev_rules.fetch_usb_rules()

    def find_matching_usb(self, rule_name: str) -> dict[str, list[str]]:
        """
        Finds matching usb(s) based on the rules contents.
        :param rule_name: The rule name to find matching usb(s) for
        :return: A dictionary of usb(s) and their meta-data. This has the format:
            {
                USB_NAME (TAB NAME): List of USB INFORMATION
                ...
            }
        """
        return self.udev_rules.find_usb_from_rule(rule_name)

    def create_udev_rules(self) -> str:
        """
        Runs the Udev Rules Class with all the relevant information and will redirect
        all it's output to a variable this is done to set the output box of the GUI
        with this text later.
        :return: The output (print statements) from the generating the UdevRules.
        """
        # Clear any previous data in the class
        self.udev_rules.clear()

        output = self.udev_rules.generate_rules()
        return output
