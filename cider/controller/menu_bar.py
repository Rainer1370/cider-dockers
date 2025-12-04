import logging

from PySide6.QtWidgets import QWidget

from cider.controller.markdown_editor import MarkDownEditorController
from cider.controller.version import VersionController
from cider.model.menu_bar import MenuBarModel, MenuData
from cider.view.menu_bar import MenuBarView

logger = logging.getLogger(__name__)


class MenuBarController:
    """
    Controller for the main window's menu bar.
    """

    def __init__(self, model: MenuBarModel, view: MenuBarView):
        self.model = model
        self.view = view

        self.markdown_editor = MarkDownEditorController(
            self.model.markdown_editor, self.view.markdown_editor
        )
        self.version = VersionController(self.model.version, self.view.version)

        self.link_views()
        self.view.add_menus(self.model.menus)

        self.set_up_callbacks()

    def link_views(self) -> None:
        self.model.documentation_button.data = self.view.markdown_editor
        self.model.version_button.data = self.view.version

    def set_up_callbacks(self) -> None:
        self.view.menu_action_clicked.connect(self.handle_menu_action_clicked)

    def handle_menu_action_clicked(self, menu_info: MenuData) -> None:
        logger.info(f"User clicked on menu item: {menu_info.label}")
        if isinstance(menu_info.data, QWidget):
            self.show_widget(menu_info.data)
        else:
            self.open_url(menu_info.data)

    def show_widget(self, widget: QWidget) -> None:
        logger.info(f"Opened widget: {widget.objectName()}")
        self.view.open_widget(widget)

    def open_url(self, url: str) -> None:
        logger.info(f"Opened url: {url}")
        self.model.open_url(url)
