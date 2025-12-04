from typing import Callable

from PySide6.QtCore import QAbstractListModel, Qt
from PySide6.QtGui import QStandardItem
from PySide6.QtWidgets import QWidget

from cider.ui.machine_editor import Ui_MachineEditor
from cider.view.utils import setup_combobox


class ComponentListManagerView(QWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.ui = Ui_MachineEditor()
        self.ui.setupUi(self)

        # Formats the dropbox with a scroll bar.
        setup_combobox(self.ui.existing_machines_dropdown)

        # Tree should start in ascending order
        self.ui.tree_view.sortByColumn(0, Qt.AscendingOrder)

        self.on_switch_toggled(self.toggle_mode_label)

    def block_existing_machine_dropdown(self, is_blocked: bool) -> None:
        """
        Blocks the signals of the existing machines dropdown.
        :param is_blocked: A boolean indicating whether the signals should be blocked.
        """
        self.ui.existing_machines_dropdown.blockSignals(is_blocked)

    def get_existing_machine_current_text(self) -> str:
        """
        Gets the current text in the existing machines dropdown.
        :return: The current text in the existing machines dropdown.
        """
        return self.ui.existing_machines_dropdown.currentText()

    def set_dropdown_model(self, model: QAbstractListModel) -> None:
        self.ui.existing_machines_dropdown.setModel(model)
        self.ui.existing_machines_dropdown.setCurrentIndex(-1)

    def set_tree_model(self, model: QAbstractListModel) -> None:
        self.ui.tree_view.setModel(model)

    def set_dropdown_text(self, text: str) -> None:
        self.ui.existing_machines_dropdown.setCurrentText(text)

    def expand_item(self, item: QStandardItem) -> None:
        if item.data(Qt.CheckStateRole) == 2:
            self.ui.tree_view.setExpanded(item.index(), True)

            # Expand the group
            if item.parent().isCheckable() is False:
                self.ui.tree_view.setExpanded(item.parent().index(), True)

    def disable_inputs(self) -> None:
        self.ui.tree_view.collapseAll()
        self.ui.existing_machines_dropdown.setDisabled(True)
        self.ui.tree_view.setDisabled(True)

    def enable_inputs(self) -> None:
        self.ui.existing_machines_dropdown.setEnabled(True)
        self.ui.tree_view.setEnabled(True)

    def toggle_mode_label(self, checked: bool) -> None:
        if checked:
            self.ui.mode_label.setText("Edit Mode")
        else:
            self.ui.mode_label.setText("View Mode")

    # Callbacks
    def on_existing_machine_selected(self, slot: Callable[[str], None]):
        self.ui.existing_machines_dropdown.currentTextChanged.connect(slot)

    def on_switch_toggled(self, slot: Callable[[bool], None]):
        self.ui.toggle_switch.toggled.connect(slot)
