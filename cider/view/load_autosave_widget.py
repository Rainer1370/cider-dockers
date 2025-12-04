from functools import partial
from typing import Callable

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QWidget

from cider.core.save_load_manager import AutoSaveContent
from cider.ui.load_autosave_widget import Ui_LoadAutosaveWidget
from cider.view.file_diff import FileDiff
from cider.view.utils import clear_grid_layout, open_widget, setup_combobox


class LoadAutosaveView(QWidget):
    file_checked = Signal(str, bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.ui = Ui_LoadAutosaveWidget()
        self.ui.setupUi(self)

        self.ui.changed_autosave_tabs.clear()

        self.set_style()

    def set_style(self) -> None:
        """
        Sets the style of the combo boxes.
        """
        setup_combobox(self.ui.source_combo)
        setup_combobox(self.ui.components_combo)
        setup_combobox(self.ui.timestamp_combo)

    def set_machine_index(self, selected_machine_index: int | None) -> None:
        """
        Sets the machine index to the given index.
        :param selected_machine_index: The index to set the machine to.
        """
        if selected_machine_index is not None:
            self.ui.source_combo.setCurrentIndex(selected_machine_index)

    def set_source_combo_box(self, source_machines: list[str]) -> None:
        """
        Sets the source combo box to the list of machines on the system.
        :param source_machines: The machines available to take settings from
        """
        self.ui.source_combo.addItems(source_machines)

    def set_component_combo_box(self, components: list[str]) -> None:
        """
        Sets the component combo box to the list of components available to load.
        :param components: A list of components that can be loaded.
        """
        self.ui.components_combo.blockSignals(True)
        self.ui.components_combo.clear()
        self.ui.components_combo.addItems(components)
        self.ui.components_combo.blockSignals(False)

    def set_timestamps_combo_box(self, timestamps: list[str]) -> None:
        """
        Sets the time stamps combo box to the list of time stamps available to load.
        :param timestamps: A list of time stamps that can be loaded.
        """
        self.ui.timestamp_combo.blockSignals(True)
        self.ui.timestamp_combo.clear()
        self.ui.timestamp_combo.addItems(timestamps)
        self.ui.timestamp_combo.blockSignals(False)

    def set_autosave_files(self, valid_files: set[str]) -> None:
        clear_grid_layout(self.ui.auto_save_grid)
        for i, file in enumerate(valid_files):
            file_checkbox = QCheckBox()
            file_checkbox.setText(file)

            file_checkbox.setChecked(True)

            file_checkbox.toggled.connect(partial(self.file_checked.emit, file))
            self.ui.auto_save_grid.addWidget(file_checkbox, i // 3, i % 3)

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

    def set_load_button_enabled(self, is_enabled: bool) -> None:
        """
        Sets the load button to be enabled or disabled.
        :param is_enabled: A boolean that represents if the load button should be
         enabled.
        """
        self.ui.load_button.setEnabled(is_enabled)

    def on_source_change(self, slot: Callable[[str], None]) -> None:
        self.ui.source_combo.currentTextChanged.connect(slot)

    def on_component_change(self, slot: Callable[[str], None]) -> None:
        self.ui.components_combo.currentTextChanged.connect(slot)

    def on_timestamp_change(self, slot: Callable[[str], None]) -> None:
        self.ui.timestamp_combo.currentTextChanged.connect(slot)

    def on_load_button_clicked(self, slot: Callable[[], None]) -> None:
        self.ui.load_button.clicked.connect(slot)


def main():
    load_setting_view = LoadAutosaveView()
    load_setting_view.show()
    return load_setting_view


if __name__ == "__main__":
    open_widget(main)
