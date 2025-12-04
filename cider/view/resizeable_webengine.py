from PySide6.QtGui import QResizeEvent
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QWidget


class ResizableWebEngineView(QWebEngineView):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.loadFinished.connect(self.resize_to_view)

    def resize_to_view(self) -> None:
        """
        Resizes the currently loaded web-page content to the size of the web engine.
        """
        self.page().runJavaScript(
            """
            document.body.style.zoom = (window.innerWidth / document.body.scrollWidth);
            """
        )

    def resizeEvent(self, event: QResizeEvent) -> None:
        """
        Resizes the webengine's displayed content when the GUI window is resized.
        :param event: The event sent to the function in which we want to add onto.
        """
        super().resizeEvent(event)
        self.resize_to_view()
