import logging

from PySide6.QtGui import QCursor, QGuiApplication
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from cider.view.utils import open_widget

logger = logging.getLogger(__name__)


class ErrorPopupWindow(QDialog):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle("Error encountered")

        self.error_label = QLabel()
        self.copy_button = QPushButton("Copy")
        self.close_button = QPushButton("Close")

        self.set_local_callbacks()
        self.setup_widget()

    def set_local_callbacks(self) -> None:
        """
        Set the local callbacks for the buttons in the error popup.
        """
        self.copy_button.clicked.connect(self.copy_error_message_to_clipboard)
        self.close_button.clicked.connect(self.close)

    def setup_widget(self) -> None:
        """
        Set up the error popup window with a label to display the error message.
        """
        main_layout = QVBoxLayout(self)
        self.error_label.setWordWrap(True)
        self.error_label.setStyleSheet("font-weight: bold;")
        main_layout.addWidget(self.error_label)

        button_layout = QHBoxLayout()
        button_layout.addWidget(self.copy_button)
        button_layout.addWidget(self.close_button)
        self.close_button.setStyleSheet("background-color: #055c9d; color: white;")

        main_layout.addLayout(button_layout)
        self.setLayout(main_layout)

    def copy_error_message_to_clipboard(self) -> None:
        """
        Copy the error message to the clipboard.
        """
        QGuiApplication.clipboard().setText(self.error_label.text())
        QToolTip.showText(
            QCursor.pos(),
            "Copied!",
            self,
            self.rect(),
            500,
        )

    def set_error_message(self, message: str) -> None:
        """
        Set the error message to be displayed in the popup.
        :param message: The error message to display.
        """
        self.setWindowTitle("Error encountered")
        self.error_label.setText(f"⚠: {message}")


def main() -> ErrorPopupWindow:
    """
    Main function to create the error popup window.
    """
    popup = ErrorPopupWindow()
    popup.set_error_message("TESTING ERROR MESSAGE")
    popup.show()
    return popup


if __name__ == "__main__":
    open_widget(main)
