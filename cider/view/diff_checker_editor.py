from pathlib import Path

from PySide6.QtWidgets import QWidget

from cider.ui.diff_checker_editor import Ui_DiffCheckerEditor


class DiffCheckerEditorView(QWidget):
    """
    The DiffChecker which will display relevant information out to the user like the
    file contents and their paths.
    """

    def __init__(self):
        super().__init__()
        self.ui = Ui_DiffCheckerEditor()
        self.ui.setupUi(self)

    def set_previous_save(self, text: str) -> None:
        """
        Sets the text for the previous save_label display which file this is showing
        """
        self.ui.previous_save_label.setText(text)

    def set_new_save(self, text: str) -> None:
        """
        Sets the text for the new save_label display which file this is showing
        """
        self.ui.new_save_label.setText(text)

    def set_file_contents_boxes(self, current: str, new: str) -> None:
        """
        Sets the previous save files_contents with the text it gets.
        :param current: The text to add to the current save file output box
        (savefile contents)
        :param new: The text to add to the new save file output box (savefile contents)
        """
        self.ui.previous_autosave_output_box.setPlainText(current)
        self.ui.new_autosave_output_box.setPlainText(new)

    def setup_output(
        self, file_contents: dict[str, str | Path], file_name: str, display_type: str
    ) -> None:
        """
        Sets up the display for the DiffChecker where it will apply and call helper
        functions to assign all the data needed
        :param file_contents: The contents of the file as well as the path of the file
        that was changed
        :param file_name: The file_name of the file that was changed
        :param display_type: Whether we are previewing changes or showing the result
        from a save/load
        """

        self.set_previous_save(f"Previous Save for {file_name}")
        self.set_new_save(f"New Save for {file_name}")
        self.ui.display_type.setText(display_type)

        current_file_path = str(file_contents.get("old_save_current_path", ""))
        new_file_path = str(file_contents.get("new_save_current_path", ""))
        self.ui.current_save_path_label.setText(current_file_path)
        self.ui.new_save_path_label.setText(new_file_path)
        self.set_file_contents_boxes(
            file_contents.get("old_save_content", ""),
            file_contents.get("new_save_content", ""),
        )
