from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QWidget

from cider.core.machine_creator import MachineCreator
from cider.model.markdown_editor import MarkDownEditorModel
from cider.model.version import VersionModel


@dataclass
class MenuData:
    """
    A data-class for storing the data for a menu object, has methods for creating
    special menu objects as well such as separators.
    """

    label: str | None
    type: MenuType
    data: str | QWidget | None = None
    children: list[MenuData] = field(default_factory=list)

    def add_children(self, children: list[MenuData]) -> None:
        """
        Adds a list of children to the menu.
        :param children: A list of sub-menus/children to add to the menu.
        """
        self.children.extend(children)

    @classmethod
    def make_seperator(cls) -> MenuData:
        """
        Makes the necessary class for a seperator in the menu.
        :return: The MenuData object for a seperator.
        """
        return MenuData(None, MenuType.IS_SEPERATOR)


class MenuType(Enum):
    """
    Enum for the type of menu item.
    """

    IS_ACTION = auto()
    IS_SEPERATOR = auto()
    IS_MENU = auto()


class MenuBarModel:
    """
    Model for the main window's menu bar. It stores the menus and their data.
    """

    def __init__(self, machine_creator: MachineCreator) -> None:
        self.machine_creator = machine_creator

        self.version = VersionModel(self.machine_creator.config_io.constants)

        self.markdown_editor = MarkDownEditorModel(
            self.machine_creator.config_io.constants
        )

        # Initialize the menus
        self.help_menu = MenuData("Help", MenuType.IS_MENU)

        self.faq = MenuData(
            "FAQ",
            MenuType.IS_ACTION,
            "https://docs.google.com/document/u/0/d/"
            "1MMtDm5TGRbzY1sgfwZI7-7atZhPP4WJw4nDKRY0cjKU/edit",
        )

        self.update_cider = MenuData(
            "How to Update Cider",
            MenuType.IS_ACTION,
            "https://docs.google.com/document/d/"
            "19njscZ_x4jhq83nmW4TajW4prq1NQCgOBPzqnb9stgI/edit",
        )

        self.jira_link = MenuData(
            "Submit an issue through Jira",
            MenuType.IS_ACTION,
            "https://sigray.atlassian.net/jira/software/projects/CS/boards/25/backlog",
        )

        self.portainer_link = MenuData(
            "Portainer",
            MenuType.IS_ACTION,
            "http://localhost:9000/#!/2/docker/containers",
        )

        self.archiver_link = MenuData(
            "Archiver",
            MenuType.IS_ACTION,
            "http://localhost:$ARCHIVER_PORT/mgmt/ui/index.html",
        )
        self.archiver_link.data = self.archiver_link.data.replace(
            "$ARCHIVER_PORT",
            self.machine_creator.evaluate_current_machine_variable("$ARCHIVER_PORT"),
        )
        self.documentation_button = MenuData("Documentation", MenuType.IS_ACTION)
        self.version_button = MenuData("About", MenuType.IS_ACTION)

        self.menus = self.make_tool_bar_menus()

    @staticmethod
    def open_url(url: str) -> None:
        """
        Opens the given url in the default browser.
        :param url: The url to open.
        """
        QDesktopServices.openUrl(QUrl(url))

    def make_tool_bar_menus(self) -> list[MenuData]:
        """
        Makes the toolbar menus for the main window.
        :return: A list of MenuData objects that represent the toolbar menus.
        """

        self.help_menu.add_children(
            [
                self.faq,
                self.jira_link,
                MenuData.make_seperator(),
                self.update_cider,
                MenuData.make_seperator(),
                self.version_button,
                self.documentation_button,
            ]
        )

        return [self.portainer_link, self.archiver_link, self.help_menu]
