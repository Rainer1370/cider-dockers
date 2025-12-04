import logging
from pathlib import Path
from typing import Dict, List

from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QTreeView, QWidget

from cider.model.fileModel import FileModel, FileTreeLabels

logger = logging.getLogger(__name__)


class MultiFileSystemTreeWithHeaders(QTreeView):
    """
    A file system tree that can display multiple custom headers with the provided
    data given to it in the form of a
    dictionary. Where the dictionary is formatted like so:

        [path_of_file, Dict["header", "value"]]
    """

    def __init__(self, parent: QWidget = None) -> None:
        super().__init__(parent)
        self.model = QStandardItemModel()
        self.setModel(self.model)

    def _add_item_to_tree(
        self,
        parent_item: QStandardItemModel | QStandardItem,
        file_path: Path,
        file_dict: Dict[str, Path | str] | None,
        file_path_role: int,
        headers: List[str],
    ) -> None:
        """
        Used to recursively add folders and files to the tree
        :param headers: The headers needed for the tree will be used to parse data not
            needed
        :param file_dict: A dictionary containing extra data not already gotten by the
            base functionality has the label as the key and the data as the value
        :param parent_item: Takes two types as both have the same command we will use
            but folders require to pass themselves while root files don't do this,
            which is why they will append directly to the model and not another item
        :param file_path: The :class:`Path` of the file
        :param file_path_role: The role that will be used to retrieve the file path
            from the .data attribute
        """
        file = FileModel(file_path)

        if file_dict is None:
            file_dict = {}
        # Gets the variable name, so we can also put it into the right dictionary key
        for label in FileTreeLabels:
            lowered_label = label.name.lower()
            if hasattr(file, lowered_label):
                data = getattr(file, lowered_label)
                file_dict[label.value] = data

        row = []
        if file_dict:
            for label in headers:
                if label in file_dict:
                    data = file_dict[label]
                    row.append(file.make_item(data, file_path_role))
        parent_item.appendRow(row)

        try:
            if file.local_path.is_dir():
                for child in file.local_path.iterdir():
                    self._add_item_to_tree(row[0], child, None, file_path_role, headers)
        except PermissionError:
            logger.error(f"Permission Denied for '{file.local_path}'")

    def add_toplevel_item(
        self, headers: List[str], files: Dict[Path, Dict[str, str]], file_path_role
    ) -> None:
        """
        Sets the tree with all the files/folders that it finds from the given files
        :param headers: The headers that are to be displayed on the tree
        :param files: The files that are to be displayed on the tree as sisters,
            their children if any will be displayed as well
        :param file_path_role: The signal that will be used to retrieve the file path
            from the .data attribute
        """

        self.model.setHorizontalHeaderLabels(headers)
        for file in files:
            file_dict = files[file]
            self._add_item_to_tree(self.model, file, file_dict, file_path_role, headers)
