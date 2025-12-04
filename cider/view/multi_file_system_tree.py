from pathlib import Path
from typing import Dict, List

from PySide6.QtCore import QDir, QFileInfo
from PySide6.QtWidgets import QFileIconProvider, QTreeWidget, QTreeWidgetItem, QWidget


class MultiFileSystemTree(QTreeWidget):
    """
    A tree widget that displays multiple file systems in a single tree.
    A file system can be a single file or folder. Note that this does not
    dynamically update when the file system is updated--its view is frozen to the state
    when we set our top-level items.

    Source: https://stackoverflow.com/questions/72608965/concatenate-two-qfilesystemmodels # noqa
    """

    def __init__(self, parent: QWidget = None):
        super().__init__(parent)
        self.iconProvider = QFileIconProvider()
        self.setHeaderLabels(["Name", "Path"])

    def add_paths_as_top_level_item(self, paths: List[Path]) -> None:
        """
        Adds the top level paths to the tree. If the path is a folder, recursively
        add its contents.
        :param paths: List of paths that we want to set as our top-level item.
        """
        for path in paths:
            _ = self.add_path_to_item(path, self.invisibleRootItem())

    def add_path_with_data_as_top_level_item(
        self,
        paths: Dict[Path, Path],
        labels: List[str],
    ) -> None:
        """
        Add the top-level path and its corresponding synced path to the tree.
        The synced path is displayed in the column next to the absolute path.

        If the path is a folder, recursively add its contents without a sync path.
        :param paths: List of paths that we want to set as our top-level item.
        :param labels: List of labels for the columns
        """
        assert len(labels) == 3, "Number of labels must be 3"
        self.setHeaderLabels(labels)
        for source, data in paths.items():
            _ = self.add_path_to_item(source, self.invisibleRootItem(), str(data))

    def add_path_to_item(
        self, source: Path, parent: QTreeWidgetItem, data: Path | str = ""
    ) -> QTreeWidgetItem:
        """
        Adds the path as a child to the parent item. If the path is a folder,
        recursively add its contents to itself.
        :param source: Path we want to add to the parent
        :param parent: Item we are adding our path to
        :param target: Data to be added to the third column of this path's row
        :return: The created tree widget item, which contains the filename and its
            absolute path.
        """
        file_info = QFileInfo(source)
        item = QTreeWidgetItem(
            parent, [file_info.fileName(), file_info.absoluteFilePath(), data]
        )
        item.setIcon(0, self.iconProvider.icon(file_info))

        # Recursively add the folder's contents
        if file_info.isDir():
            info_list = QDir(file_info.absoluteFilePath()).entryInfoList(
                filters=QDir.AllEntries | QDir.NoDotAndDotDot, sort=QDir.DirsFirst
            )
            for childInfo in info_list:
                self.add_path_to_item(childInfo, item)
        return item
