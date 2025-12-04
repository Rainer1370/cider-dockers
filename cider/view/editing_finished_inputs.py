from PySide6.QtCore import Signal
from PySide6.QtWidgets import QLineEdit, QTextEdit, QWidget


class TextReturnLineEdit(QLineEdit):
    editing_finished_text = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.editingFinished.connect(self._editing_finished)

    def _editing_finished(self) -> None:
        self.editing_finished_text.emit(self.text())


class EditingFinishedTextEdit(QTextEdit):
    editing_finished_text = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        self._editing_finished()

    def _editing_finished(self) -> None:
        self.editing_finished_text.emit(self.toPlainText())
