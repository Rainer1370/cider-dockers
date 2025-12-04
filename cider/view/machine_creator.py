from typing import Callable

from PySide6.QtCore import QAbstractItemModel, QAbstractListModel
from PySide6.QtWidgets import QComboBox, QLineEdit, QWidget

from cider.ui.machine_creator import Ui_MachineCreator
from cider.view.utils import open_widget


class MachineCreatorView(QWidget):
    @staticmethod
    def outline_error(widget: QLineEdit | QComboBox, text: str) -> None:
        """
        Outline the widget's border in red if its text is empty
        :param widget: Widget whose border we want to outline
        :param text: The widget's current text value
        """
        if text == "":
            # Ensure the height of the widget doesn't change when we add the border
            # (1 px on top and bottom line each)
            height = widget.height() - 2
            widget.setStyleSheet(f"border: 1px solid red; height: {height}px")
        else:
            widget.setStyleSheet("")

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.ui = Ui_MachineCreator()
        self.ui.setupUi(self)

        self.ui.progress_bar.setValue(0)

    def set_dropdown_model(self, model: QAbstractListModel) -> None:
        self.ui.existing_machines_dropdown.setModel(model)
        self.ui.existing_machines_dropdown.setCurrentIndex(-1)

    def set_settings_model(self, model: QAbstractItemModel) -> None:
        self.ui.settings_table.setModel(model)

    def set_dropdown_text(self, serial_number: str) -> None:
        self.ui.existing_machines_dropdown.setCurrentText(serial_number)

    def block_dropdown_signal(self, should_block: bool) -> None:
        self.ui.existing_machines_dropdown.blockSignals(should_block)

    def outline_input(self) -> None:
        """
        Outline the serial number input in red if it's empty.
        """
        text = self.ui.serial_number_input.text()
        self.outline_error(self.ui.serial_number_input, text)

    def outline_dropdown(self) -> None:
        """
        Outline the existing machines dropdown in red if it's empty.
        """
        text = self.ui.existing_machines_dropdown.currentText()
        self.outline_error(self.ui.existing_machines_dropdown, text)

    def start_installation(self) -> None:
        self.ui.install_button.setEnabled(False)
        self.ui.progress_bar.setMaximum(0)

    def stop_installation(self) -> None:
        self.ui.install_button.setEnabled(True)
        self.ui.progress_bar.setMaximum(100)

    # Callbacks
    def on_serial_number_entered(self, slot: Callable[[str], None]) -> None:
        # Allow us to pass in the serial
        def callback_with_text():
            serial_number = self.ui.serial_number_input.text()
            slot(serial_number)

        self.ui.serial_number_input.editingFinished.connect(callback_with_text)

    def on_existing_machine_selected(self, slot: Callable[[str], None]):
        self.ui.existing_machines_dropdown.currentTextChanged.connect(slot)

    def on_add_setting_clicked(self, slot: Callable[[], None]):
        self.ui.add_setting_button.clicked.connect(slot)

    def on_remove_setting_clicked(self, slot: Callable[[int], None]):
        def callback_with_row(clicked: bool):
            row = self.ui.settings_table.currentIndex().row()
            slot(row)

        self.ui.remove_setting_button.clicked.connect(callback_with_row)

    def on_create_clicked(self, slot: Callable[[], None]) -> None:
        self.ui.create_button.clicked.connect(slot)

    def on_install_clicked(self, slot: Callable[[], None]) -> None:
        self.ui.install_button.clicked.connect(slot)


def main() -> None:
    widget = MachineCreatorView()
    widget.show()


if __name__ == "__main__":
    open_widget(main)
