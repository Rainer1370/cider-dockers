from typing import Callable

from PySide6.QtWidgets import QWidget

from cider.core.save_load_manager import AutoSaveContent
from cider.ui.save_load_setting_widget import Ui_SaveLoadSettingsWidget
from cider.view.file_diff import FileDiff
from cider.view.utils import setup_combobox


class SaveLoadSettingView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)

        self.ui = Ui_SaveLoadSettingsWidget()
        self.ui.setupUi(self)

        setup_combobox(self.ui.machines_combo_box)

    def set_machines_combo_box(self, machines: list[str]) -> None:
        """
        Sets the machines combo box to the list of machines on the system. Also blocks
        the signals to avoid callbacks from triggering.
        :param machines: A list of machines available.
        """
        self.ui.machines_combo_box.blockSignals(True)
        self.ui.machines_combo_box.clear()
        self.ui.machines_combo_box.addItems(machines)
        self.ui.machines_combo_box.blockSignals(False)

    def toggle_load_button(self, enabled: bool) -> None:
        """
        Toggles the load button to be enabled or disabled.
        :param enabled: A boolean to enable or disable the load button.
        """
        self.ui.load_button.setEnabled(enabled)

    def set_changed_component_output(
        self, changed_component_output: dict[str, list[AutoSaveContent]]
    ) -> None:
        """
        Sets the changed component output to the view.
        :param changed_component_output: The dictionary of the changed component output.
        """

        self.ui.changed_autosave_tabs.clear()

        for component_name, component_data in changed_component_output.items():
            for file in component_data:
                file_diff = FileDiff()

                file_diff.set_diff(file)
                self.ui.changed_autosave_tabs.addTab(
                    file_diff, f"{component_name} - {file.file_name}"
                )

    def set_machines_combo_to_selected_machine(self, selected_machine: str) -> None:
        """
        Sets the machines combo box to the selected machine.
        :param selected_machine: The machine to set the combo box to.
        """
        self.ui.machines_combo_box.setCurrentText(selected_machine)

    def on_machines_combo_box_changed(self, slot: Callable[[str], None]) -> None:
        self.ui.machines_combo_box.currentTextChanged.connect(slot)

    def on_ip_address_box_toggled(self, slot: Callable[[bool], None]) -> None:
        self.ui.ip_address_box.toggled.connect(slot)

    def on_os_version_box_toggled(self, slot: Callable[[bool], None]) -> None:
        self.ui.os_version_box.toggled.connect(slot)

    def on_usb_rules_box_toggled(self, slot: Callable[[bool], None]) -> None:
        self.ui.usb_rules_box.toggled.connect(slot)

    def on_save_all_components_box_toggled(self, slot: Callable[[bool], None]) -> None:
        self.ui.save_all_components_box.toggled.connect(slot)

    def on_save_button_clicked(self, slot: Callable[[], None]) -> None:
        self.ui.save_button.clicked.connect(slot)

    def on_load_button_clicked(self, slot: Callable[[], None]) -> None:
        self.ui.load_button.clicked.connect(slot)
