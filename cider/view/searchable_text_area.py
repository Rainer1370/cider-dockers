from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import (
    QKeyEvent,
    QKeySequence,
    QResizeEvent,
    QShortcut,
    QTextDocument,
)
from PySide6.QtWidgets import QHBoxLayout, QLineEdit, QPushButton, QTextEdit, QWidget

from cider.view.utils import open_widget


class SearchbarWithButtons(QWidget):
    on_search = Signal(str, bool)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("Search...")

        self.up_button = QPushButton("▲")
        self.up_button.clicked.connect(self.on_reverse_search)

        self.down_button = QPushButton("▼")
        self.down_button.clicked.connect(self.on_forward_search)

        self.close_button = QPushButton("✖")
        self.close_button.clicked.connect(self.hide)

        self.set_up_layout()
        self.hide()

    def set_up_layout(self) -> None:
        """
        Sets up the layout of the search bar with the buttons.
        """
        layout = QHBoxLayout()

        layout.addWidget(self.search_bar)

        layout.addWidget(self.up_button)
        layout.addWidget(self.down_button)

        layout.addWidget(self.close_button)

        self.setLayout(layout)

    def on_forward_search(self) -> None:
        """
        Emits the search signal with a False boolean meaning not a backwards search.
        """
        self.on_search.emit(self.search_bar.text(), False)

    def on_reverse_search(self) -> None:
        """
        Emits the search signal with a True boolean meaning a backwards search.
        """
        self.on_search.emit(self.search_bar.text(), True)

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """
        Overrides the key press event to allow for the enter key to be used to search
        forwards.
        :param event: The key event.
        """
        if event.key() == Qt.Key.Key_Return or event.key() == Qt.Key.Key_Enter:
            self.on_forward_search()
        else:
            super().keyPressEvent(event)


class SearchableTextArea(QTextEdit):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.search_bar_widget = SearchbarWithButtons(self)

        self.shortcut = QShortcut(QKeySequence("Ctrl+F"), self)

        # Fixes issue with multiple of the same shortcut being used in the same window
        # context
        self.shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)

        self.shortcut.activated.connect(self.show_search_bar)

        self.search_bar_widget.on_search.connect(self.find_text)

    def show_search_bar(self) -> None:
        """
        Shows the search bar widget, moves the search bar into place and focuses on the
        search bar.
        """
        self.search_bar_widget.show()
        self.move_search_bar()
        self.search_bar_widget.search_bar.setFocus()

    def move_search_bar(self) -> None:
        """
        Moves the search bar to the bottom right of the QTextEdit.
        """
        target_width = self.width() - self.search_bar_widget.width()
        if self.verticalScrollBar().isVisible():
            target_width -= self.verticalScrollBar().width()

        self.search_bar_widget.move(target_width, 0)

    def find_text(self, text: str, is_backwards: bool = False) -> None:
        """
        Finds the text in the QTextEdit, and loops to the beginning if not found.
        :param text: The text to search for.
        :param is_backwards: An optional boolean that represents if the search should be
         done forwards or backwards.
        """
        # Get the current cursor and document
        cursor = self.textCursor()
        document = self.document()

        # Set up the search flag
        search_flag = QTextDocument.FindFlag(0)
        if is_backwards:
            search_flag = QTextDocument.FindFlag.FindBackward

        # Search forward from the current cursor position
        found_cursor = document.find(text, cursor, search_flag)

        # If not found, search from the beginning of the document
        if found_cursor.isNull():
            if is_backwards:
                if document.characterCount() > 0:
                    cursor.setPosition(document.characterCount() - 1)
            else:
                cursor.setPosition(0)
            found_cursor = document.find(text, cursor, search_flag)

        # If found, set the cursor to the found position
        if not found_cursor.isNull():
            self.setTextCursor(found_cursor)

    def resizeEvent(self, event: QResizeEvent) -> None:
        """
        Moves the search bar on a resize event, which allows it to always be in place.
        :param event: The resize event.
        """
        super().resizeEvent(event)
        self.move_search_bar()


def main():
    load_setting_view = SearchableTextArea()
    load_setting_view.show()
    return load_setting_view


if __name__ == "__main__":
    open_widget(main)
