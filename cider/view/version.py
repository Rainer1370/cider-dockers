from pathlib import Path
from typing import Callable

from PySide6.QtGui import QCursor, QGuiApplication, QPixmap, Qt
from PySide6.QtWidgets import QLabel, QPushButton, QToolTip, QWidget

from cider.ui.version import Ui_VersionInfo
from cider.view.utils import open_widget


class VersionView(QWidget):
    def __init__(self):
        super().__init__()
        self.ui = Ui_VersionInfo()
        self.ui.setupUi(self)
        self.background_image = QLabel()

    @property
    def version_number(self) -> QPushButton:
        return self.ui.version_number

    # Callbacks
    def on_version_number_clicked(self, slot: Callable[[], None]) -> None:
        self.version_number.clicked.connect(slot)

    # Methods
    def set_background(self, logo_path: Path) -> None:
        """
        Sets the background image of the view.
        :param logo_path: The path to the background image.
        """
        pixmap = QPixmap(logo_path)
        resized_pixmap = pixmap.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.background_image.setPixmap(resized_pixmap)

        # Adds image ontop of the layout
        self.ui.grid_container.addWidget(self.background_image, 0, 0)
        # Puts image underneath the ui (text) effectively overlaying the ui ontop
        self.background_image.lower()

    def set_version(self, version: str) -> None:
        """
        Sets the version number label in the view.
        :param version: The version number to set.
        """
        self.version_number.setText(version)

    def set_copyright(self, copyright_text) -> None:
        """
        Sets the copyright label in the view.
        :param copyright_text: The copyright text to set.
        """
        self.ui.copyright_label.setText(copyright_text)

    def copy_version(self) -> None:
        """
        Copies the version number to the clipboard.
        """
        QGuiApplication.clipboard().setText(self.version_number.text())
        QToolTip.showText(
            QCursor.pos(),
            "Copied!",
            self.version_number,
            self.version_number.rect(),
            500,
        )


def main() -> VersionView:
    test_view = VersionView()
    test_view.show()
    return test_view


if __name__ == "__main__":
    open_widget(main)
