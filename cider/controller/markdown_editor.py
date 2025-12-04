from PySide6.QtCore import QModelIndex, Qt

from cider.core.constants import PathConstants
from cider.model.markdown_editor import MarkDownEditorModel
from cider.view.markdown_editor import MarkDownEditorView
from cider.view.utils import open_widget


class MarkDownEditorController:
    def __init__(self, model: MarkDownEditorModel, view: MarkDownEditorView):
        self.model = model
        self.view = view

        self.set_callbacks()

        self.view.set_items_in_tree(self.model.files)
        # Initialize web engine view to a blank page
        self.view.set_web_engine(*self.model.get_initial_content())

    def set_callbacks(self):
        self.view.on_markdown_file_double_clicked(self.open_file_and_convert)

    def open_file_and_convert(
        self, data_role: Qt.ItemDataRole.UserRole, index: QModelIndex
    ) -> None:
        """
        Opens the file selected by the user and sets the web engines content to the new
        html text.
        :param index: The index (file) of the tree that was clicked on that has hidden
         data like its path.
        :param data_role: An integer role that this hidden data was stored at.
        """
        html_content, file = self.model.convert_markdown_file_to_html(index, data_role)
        self.view.set_web_engine(html_content, file)


def main():
    constants = PathConstants()
    test_model = MarkDownEditorModel(constants)
    test_view = MarkDownEditorView()
    test_controller = MarkDownEditorController(test_model, test_view)
    test_controller.view.show()
    return test_controller


if __name__ == "__main__":
    open_widget(main)
