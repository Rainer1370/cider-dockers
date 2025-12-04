from PySide6.QtWidgets import QWidget

from cider.core.save_load_manager import AutoSaveContent
from cider.ui.file_diff import Ui_FileDiff
from cider.view.utils import ScrollAreaSyncer, open_widget


class FileDiff(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent=parent)
        self.ui = Ui_FileDiff()
        self.ui.setupUi(self)
        self.scroll_syncer = ScrollAreaSyncer(
            self.ui.source_scroll_area_text, self.ui.destination_scroll_area_text
        )

    def set_diff(self, file_data: AutoSaveContent) -> None:
        """
        Sets the auto save content of the two files in the GUI.
        :param file_data: A data class that holds the file data.
        """
        self.ui.source_path.setText(str(file_data.source_file_path))
        self.ui.source_scroll_area_text.setText(file_data.previous_content)

        self.ui.destination_path.setText(str(file_data.destination_file_path))
        self.ui.destination_scroll_area_text.setText(file_data.new_content)


def main():
    diff = FileDiff()
    diff.show()
    return diff


if __name__ == "__main__":
    open_widget(main)
