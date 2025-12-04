import logging

from cider.model.udev_rules_creator import UdevRulesCreatorModel
from cider.view.udev_rules_creator import UdevRulesCreatorView
from cider.view.utils import open_widget

logger = logging.getLogger(__name__)


class UdevRulesCreatorController:
    def __init__(self, model: UdevRulesCreatorModel, view: UdevRulesCreatorView):
        self.view = view
        self.model = model

        self.view.set_combo_box(self.model.usb_devices)
        self.view.set_usb_rules_combo(self.model.usb_rules)

        # Set up usb information for initialization
        if len(self.model.usb_devices) > 0:
            self.view.set_usb_information(self.model.selected_usb_device_info)

        if len(self.model.usb_rules) > 0:
            self.find_matching_usb(self.model.usb_rules[0])

        self.set_callbacks()

    def set_callbacks(self):
        self.view.on_filename_changed(self.set_filename)
        self.view.on_usb_alias_changed(self.set_usb_alias)
        self.view.on_will_generate_rule_file_changed(self.set_will_generate_rule_file)
        self.view.on_run_button_clicked(self.make_udev_rules)
        self.view.on_include_serial_id_toggled(self.set_include_serial_in_rules)
        self.view.on_combo_box_text_changed(self.set_usb_name)
        self.view.on_usb_rules_combo_changed(self.find_matching_usb)
        self.view.on_reload_rules_button_clicked(self.reload_usb_rules)

    def find_matching_usb(self, rule_name: str) -> None:
        """
        Finds any matching usb(s) that are in the rule given.
        :param rule_name: The name of the rule to read and check for matching usb(s)
        """
        matching_usb = self.model.find_matching_usb(rule_name)

        logger.info(f"Rule file set to '{rule_name}'")

        if matching_usb:
            self.view.toggle_error_message_visibility(False)
            self.view.set_usb_viewer_tabs(matching_usb)
        else:
            self.view.toggle_error_message_visibility(True)

    def reload_usb_rules(self) -> None:
        """
        Loads new usb rules and updates the rule combo-box with the new rules.
        """
        self.model.load_usb_rules()
        self.view.set_usb_rules_combo(self.model.usb_rules)

    def set_filename(self, filename: str) -> None:
        """
        Sets the rule filename in the model
        :param filename: The file name of the rule.
        """
        self.model.filename = filename

    def set_usb_name(self, usb_name: str) -> None:
        """
        Sets the selected usb in the model based off of the given usb name, and sets the
        usb information gotten from the usb.
        :param usb_name: The name of the usb to select.
        """
        self.model.selected_usb_device = usb_name
        self.view.set_usb_information(self.model.selected_usb_device_info)

    def set_usb_alias(self, usb_alias: str) -> None:
        """
        Sets the alias for the usb rule to be used as a symlink found in /dev.
        :param usb_alias: The alias for the usb.
        """
        self.model.usb_alias = usb_alias

    def set_will_generate_rule_file(self, is_test: bool) -> None:
        """
        Sets the boolean for controlling whether to generate a rule file or just for a
        test run.
        :param is_test: A boolean that represents whether to create a rule file or not.
        """
        self.model.will_generate_rule_file = is_test

    def set_include_serial_in_rules(self, include_serial_in_rules: bool) -> None:
        """
        Sets a boolean to control whether to include the serial number in the usb rule.
        :param include_serial_in_rules: A boolean for including the serial number in the
         usb rule or not.
        """
        self.model.include_serial_in_rules = include_serial_in_rules

    def make_udev_rules(self) -> None:
        """
        Generates the udev rules and sets the output into the output box.
        """
        output = self.model.create_udev_rules()
        self.change_output_box(output)
        self.reload_usb_rules()

        # Update USB Information
        self.view.set_usb_information(self.model.selected_usb_device_info)

    def change_output_box(self, output: str) -> None:
        """
        Calls the view function to change the contents of the output box in the GUI
        """
        self.view.set_output_box(output)


def create_udev_rules_creator_controller() -> UdevRulesCreatorController:
    test_model = UdevRulesCreatorModel()
    test_view = UdevRulesCreatorView()
    controller = UdevRulesCreatorController(test_model, test_view)

    controller.view.show()
    return controller


if __name__ == "__main__":
    open_widget(create_udev_rules_creator_controller)
