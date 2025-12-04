from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMenu, QMenuBar, QWidget

from cider.model.menu_bar import MenuData, MenuType
from cider.view.markdown_editor import MarkDownEditorView
from cider.view.version import VersionView


class MenuBarView(QObject):
    """
    View for the main window's menu bar. Creates adding menus to the menu bar, and
    creating the floating widgets for the main window

    Inherits from QObject to allow for signals to be emitted.
    """

    menu_action_clicked = Signal(MenuData)

    def __init__(self, menu_bar: QMenuBar):
        super().__init__()
        self.menu_bar = menu_bar

        self.markdown_editor = MarkDownEditorView()
        self.version = VersionView()

    def add_menu(self, parent: QMenu | QMenuBar, menu_object: MenuData) -> None:
        """
        Adds a menu to the parent menu, and recursively adds its children.
        :param parent: The parent menu or menu bar to add the menu object to.
        :param menu_object: The menu object to add to its parent.
        """
        if menu_object.type == MenuType.IS_ACTION:
            parent.addAction(
                menu_object.label,
                lambda _action=menu_object: self.menu_action_clicked.emit(_action),
            )
        elif menu_object.type == MenuType.IS_MENU:
            menu = QMenu(menu_object.label)
            parent.addMenu(menu)
            for child in menu_object.children:
                self.add_menu(menu, child)
        else:
            parent.addSeparator()

    def add_menus(self, menus: list[MenuData]) -> None:
        """
        Adds a list of menus to the menu bar.
        :param menus: A list of menus and their data to add to the menu bar.
        """
        for menu in menus:
            self.add_menu(self.menu_bar, menu)

    @staticmethod
    def open_widget(widget: QWidget) -> None:
        """
        Opens the given widget.
        :param widget: The widget to open.
        """
        widget.show()
