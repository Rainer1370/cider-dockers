from functools import partial
from typing import Callable

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QWidget

from cider.core.save_load_manager import AutoSaveContent
from cider.ui.save_autosave_widget import Ui_SaveAutosaveWidget
from cider.view.file_diff import FileDiff
from cider.view.utils import clear_grid_layout, setup_combobox


class SaveAutosaveView(QWidget):
    file_checked = Signal(str, bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.ui = Ui_SaveAutosaveWidget()
        self.ui.setupUi(self)

        self.ui.changed_autosave_tabs.clear()

    def set_machine_combo_boxes(
        self,
        source_machines: list[str],
        save_machines: list[str],
        selected_machine_index: int | None,
    ) -> None:
        """
        Sets the machine combo boxes to the list of machines on the system.
        :param source_machines: The machines available to take settings from
        :param save_machines:  The machines available to put new settings into
        :param selected_machine_index: The index of the selected_machine_index
        """
        self.ui.machine_to_save_to.addItems(source_machines)
        if selected_machine_index is not None:
            self.ui.machine_to_save_to.setCurrentIndex(selected_machine_index)
        setup_combobox(self.ui.machine_to_save_to)

        self.ui.source.addItems(save_machines)
        setup_combobox(self.ui.source)

    def set_component_combo_box(self, components: list[str]) -> None:
        """
        Sets the component combo box to the list of components available to save.
        :param components: A list of components that are able to be saved.
        """
        self.ui.components.blockSignals(True)
        self.ui.components.clear()
        self.ui.components.addItems(components)
        setup_combobox(self.ui.components)
        self.ui.components.blockSignals(False)

    def set_files(self, valid_files: set[str]) -> None:
        """
        Sets the files checkboxes that are available to save.
        :param valid_files: A set of the files that are valid to save.
        """
        clear_grid_layout(self.ui.valid_file_grid)
        for i, file in enumerate(valid_files):
            file_checkbox = QCheckBox()
            file_checkbox.setText(file)

            file_checkbox.setChecked(True)

            file_checkbox.toggled.connect(partial(self.file_checked.emit, file))
            self.ui.valid_file_grid.addWidget(file_checkbox, i // 3, i % 3)

    def set_save_button_enabled(self, is_enabled: bool) -> None:
        """
        Sets the save button to be enabled or disabled.
        :param is_enabled: A boolean that represents if the save button should be
         enabled.
        """
        self.ui.save_button.setEnabled(is_enabled)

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

    def on_save_button_clicked(self, slot: Callable[[], None]) -> None:
        self.ui.save_button.clicked.connect(slot)

    def on_source_change(self, slot: Callable[[str], None]) -> None:
        self.ui.source.currentTextChanged.connect(slot)

    def on_component_change(self, slot: Callable[[str], None]) -> None:
        self.ui.components.currentTextChanged.connect(slot)

    def on_machine_to_save_to_change(self, slot: Callable[[str], None]) -> None:
        self.ui.machine_to_save_to.currentTextChanged.connect(slot)
