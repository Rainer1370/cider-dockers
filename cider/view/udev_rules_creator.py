from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget

from cider.ui.udev_rules_creator import Ui_UdevRulesCreator
from cider.view.usb_information_viewer import USBInformationViewer
from cider.view.utils import open_widget


class UdevRulesCreatorView(QWidget):
    """
    View class of the UdevRulesCreator Widget, handles the qt side of things display
    and gathering information to send to the controller. We take in all the information
    from the inputs and send to the model, and send the run signal when the
    run button is clicked.
    """

    def __init__(self):
        super().__init__()
        self.ui = Ui_UdevRulesCreator()
        self.ui.setupUi(self)

        # Set up a scrollbar for the combobox
        self.ui.port_number_input.view().setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )
        self.ui.port_number_input.view().setAutoScroll(False)

    def set_usb_information(self, usb_information: list[str]) -> None:
        """
        Sets the usb information for the selected usb.
        :param usb_information: A list of the usb information.
        """
        self.ui.usb_information_viewer.set_usb_information(usb_information)

    def set_usb_rules_combo(self, usb_rules: list[str]) -> None:
        """
        Sets the usb rules combo-box with the given rules.
        :param usb_rules: The given rules to set in the combo-box
        """
        self.clear_usb_rules()

        for rule in usb_rules:
            self.ui.usb_rules_combo.addItem(rule)

    def clear_usb_rules(self) -> None:
        """
        Clears the usb rules and blocks the signals to avoid any callbacks from
        triggering.
        """
        self.ui.usb_rules_combo.blockSignals(True)
        self.ui.usb_rules_combo.clear()
        self.ui.usb_rules_combo.blockSignals(False)

    def set_usb_viewer_tabs(self, matching_usb: dict[str, list[str]]) -> None:
        """
        Sets the usb viewer tabs with the usb information given in the dictionary.
        :param matching_usb: A dictionary holding the tab name and usb information. In
         the format:
            {
                TAB_NAME: List of USB Information
                ...
            }
        """
        self.clear_usb_viewer_tabs()
        for usb_name, usb_info in matching_usb.items():
            information_viewer = USBInformationViewer()
            information_viewer.set_usb_information(usb_info)
            self.ui.usb_viewer_tab_widget.addTab(information_viewer, usb_name)

    def toggle_error_message_visibility(self, is_visible: bool) -> None:
        """
        Toggles the error message and matching usb tabs visibility making sure that
         only one will always be shown.
        """
        self.ui.no_found_usb_label.setVisible(is_visible)
        self.ui.usb_viewer_tab_widget.setVisible(not is_visible)

    def clear_usb_viewer_tabs(self) -> None:
        """
        Clears the tabs in the usb viewer.
        """
        self.ui.usb_viewer_tab_widget.clear()

    def set_combo_box(self, usb_devices: list[str]) -> None:
        """
        Sets the port_combobox with the items given
        :param usb_devices: A list of the named tuple udev_item_struct
        """
        for device in usb_devices:
            self.ui.port_number_input.addItem(device)

    def on_reload_rules_button_clicked(self, slot: Callable[[], None]):
        self.ui.reload_rules_button.clicked.connect(slot)

    def on_usb_rules_combo_changed(self, slot: Callable[[str], None]):
        self.ui.usb_rules_combo.currentTextChanged.connect(slot)

    def on_combo_box_text_changed(self, slot: Callable[[str], None]):
        self.ui.port_number_input.currentTextChanged.connect(slot)

    def on_filename_changed(self, slot: Callable[[str], None]):
        self.ui.filename_input.textChanged.connect(slot)

    def on_will_generate_rule_file_changed(self, slot: Callable[[bool], None]):
        self.ui.generate_file_input.stateChanged.connect(slot)

    def on_usb_alias_changed(self, slot: Callable[[str], None]):
        self.ui.usb_alias_input.textChanged.connect(slot)

    def set_output_box(self, output: str) -> None:
        self.ui.output_box.setText(output)

    def on_run_button_clicked(self, slot: Callable[[], None]):
        self.ui.run_button.clicked.connect(slot)

    def on_include_serial_id_toggled(self, slot: Callable[[bool], None]):
        self.ui.include_serial_id_input.toggled.connect(slot)


def main():
    widget = UdevRulesCreatorView()
    widget.show()


if __name__ == "__main__":
    open_widget(main)
