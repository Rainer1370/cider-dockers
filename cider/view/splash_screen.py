from pathlib import Path

from PySide6.QtCore import QObject
from PySide6.QtGui import QPixmap, Qt
from PySide6.QtWidgets import QSplashScreen


class SplashScreenView(QObject):
    def __init__(self):
        super().__init__(parent=None)
        self.splash = QSplashScreen()

    def set_splashscreen(self, image_path: Path) -> None:
        """
        Sets the pixmap for the splash screen using the image_path obtained from the
        model. The image is resized to the right resolution for the splash screen's
        size.
        :param image_path: The path to the image on the splash screen
        """
        pixmap = QPixmap(image_path)
        scaled_pixmap = pixmap.scaled(
            1200,
            627,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.splash.setPixmap(scaled_pixmap)

    def hide_splash_screen(self) -> None:
        """
        Closes the splash screen from the view of the user
        """
        self.splash.close()

    def show_splash_screen(self) -> None:
        """
        Shows the splash screen.
        """
        self.splash.show()
