import logging

from PySide6.QtCore import QStringListModel
from PySide6.QtGui import QStandardItem, QStandardItemModel, Qt

from cider.core.machine_creator import MachineCreator

logger = logging.getLogger(__name__)


class MachineCreatorModel:
    """
    Model for creating a machine config file. Uses Qt implementations of models to
    ensure two-way data binding.
    """

    def __init__(self, context: MachineCreator) -> None:
        self.context = context

        self.existing_machines = QStringListModel(self.context.existing_machines)
        self.should_update_context = True
        self.settings = QStandardItemModel()
        self.set_settings()

        # Prevent new columns from being added--always drop in the first column
        self.settings.dropMimeData = self.dropMimeData.__get__(self.settings)

        self.set_up_callbacks()

    @property
    def serial_number(self) -> str:
        return self.context.serial_number

    @serial_number.setter
    def serial_number(self, value: str):
        self.context.serial_number = value

    def dropMimeData(self, data, action, row, col, parent):
        """
        Always move the entire row, and don't allow column "shifting"
        """
        response = super(QStandardItemModel, self).dropMimeData(
            data, Qt.CopyAction, row, 0, parent
        )
        return response

    def set_up_callbacks(self) -> None:
        self.settings.itemChanged.connect(self.on_item_changed)

    def set_settings(self) -> None:
        # We're grabbing values from the context, so it won't make sense to
        # trigger updating the context again
        self.should_update_context = False

        self.settings.clear()
        for key, value in self.context.settings.items():
            self.add_setting(key, value)

        self.should_update_context = True

    def add_setting(self, key: str = "", value: str = "") -> None:
        key_item = QStandardItem(key)
        value_item = QStandardItem(value)
        self.settings.appendRow([key_item, value_item])

        # Prevent values from being erased from when user is dragging and dropping rows
        key_item.setDropEnabled(False)
        value_item.setDropEnabled(False)

    def remove_setting(self, row: int) -> None:
        key = self.settings.item(row, 0).text()
        del self.context.settings[key]
        self.settings.removeRow(row)

        logger.info(f"Removed {key} from settings")

    def load_machine_settings(self, serial_number: str) -> None:
        self.context.load_machine_settings(serial_number)
        self.set_settings()

    def save_machine_settings(self) -> None:
        result = self.context.save_config()
        if result:
            self.existing_machines.setStringList(self.context.existing_machines)

    def install_machine(self) -> None:
        self.context.install_machine()

    # Callbacks
    def on_item_changed(self, item: QStandardItem) -> None:
        if not self.should_update_context:
            return

        row = item.row()
        key = self.settings.item(row, 0).text()
        value = item.text()

        self.context.settings[key] = value
        logger.info(f"Changed value of {key} to {value}")
