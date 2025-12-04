from PySide6.QtWidgets import QFormLayout, QLabel, QWidget

from cider.ui.usb_information import Ui_USBInformationViewer


class USBInformationViewer(QWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent=parent)
        self.ui = Ui_USBInformationViewer()
        self.ui.setupUi(self)

    def set_usb_information(self, usb_information: list[str]) -> None:
        for i, value in enumerate(usb_information):
            information = QLabel()
            information.setText(value)

            # Specify the field part of the form
            field_role = QFormLayout.ItemRole.FieldRole

            information_container = self.ui.usb_information_container
            existing_item = information_container.itemAt(i, field_role)
            if existing_item is not None:
                information_container.removeItem(existing_item)
            information_container.setWidget(i, field_role, information)
