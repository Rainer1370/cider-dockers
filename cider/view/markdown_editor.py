from functools import partial
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QModelIndex, QUrl
from PySide6.QtGui import Qt
from PySide6.QtWidgets import QWidget

from cider.ui.markdown_editor import Ui_MarkDownEditor


class MarkDownEditorView(QWidget):
    def __init__(self):
        super().__init__()
        self.ui = Ui_MarkDownEditor()
        self.ui.setupUi(self)
        self.path_item_role = Qt.ItemDataRole.UserRole

    def set_items_in_tree(self, files: list[Path]) -> None:
        """
        Sets the items in the tree view
        :param files: The files to add to the toplevel of the tree
        """
        file_dictionary = {}
        for file in files:
            file_dictionary[file] = {}

        self.ui.file_tree.add_toplevel_item(
            ["Name"], file_dictionary, self.path_item_role
        )

    def set_web_engine(self, html_content: str, file_path: Path) -> None:
        """
        Sets the web engine to the local url and sets the content to be the markdown
        file turned into html content.
        :param html_content: The markdown file converted into html content.
        :param file_path: The path to the markdown file, this is needed for internal
         images to be rendered.
        """
        local_url = QUrl.fromLocalFile(file_path)
        self.ui.webEngineView.setHtml(html_content, local_url)

    def on_markdown_file_double_clicked(
        self, slot: Callable[[Qt.ItemDataRole.UserRole, QModelIndex], None]
    ):
        self.ui.file_tree.doubleClicked.connect(partial(slot, self.path_item_role))
