from pathlib import Path

from PySide6.QtGui import QIcon, QPixmap, Qt
from PySide6.QtWidgets import QMainWindow

from cider.ui.main_window import Ui_MainWindow
from cider.view.menu_bar import MenuBarView


class MainWindowView(QMainWindow):
    """
    View for displaying a :class:`DockerComponent`'s data.
    """

    def __init__(self):
        super().__init__()
        self.ui = Ui_MainWindow()
        self.ui.setupUi(self)
        self.menu_bar = MenuBarView(self.ui.menu_bar)

    def set_window_icon(self, icon_path: Path) -> None:
        """
        Sets the window icon to the given icon path
        :param icon_path: The path to the icon
        """
        pixmap = QPixmap(str(icon_path))

        # Scale the pixmap in order to smooth the image (less pixelated)
        scaled_pixmap = pixmap.scaled(
            128,
            128,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        icon = QIcon(scaled_pixmap)
        self.setWindowIcon(icon)
