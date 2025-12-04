from enum import Enum
from pathlib import Path

from PySide6.QtCore import QFileInfo, QLocale
from PySide6.QtGui import QStandardItem
from PySide6.QtWidgets import QFileIconProvider


class FileTreeLabels(Enum):
    """
    Holds the formatted header version of the labels that will show up in the tree.

    These top labels have the variable name (left of =) to be the same as the variable
    name in the FileModel class that it points to, and is case-insensitive.
    This is because the MultiSystemFileTreeWithHeaders will use this to the variable
    names to get the right data from the FileModel class.

    Custom Labels do not need to follow the rule above, they just need to supply a
    formatted value for the header.
    """

    NAME = "Name"
    LOCAL_PATH = "Local Path"
    SIZE = "Size"
    TYPE = "Type"
    DATE_MODIFIED = "Date Modified"

    # Custom Labels
    DOCKER_PATH = "Docker Path"


class FileModel:
    """
    Class holding information and methods for making :class:`QStandardItem`'s for the
    build_tree viewer.
    """

    def __init__(self, file_path: Path):
        self.local_path = file_path
        self.file_info = QFileInfo(str(file_path))
        self.size = self.convert_size()
        self.name = self.local_path.stem + self.local_path.suffix
        self.type = self.get_type()
        self.date_modified = self.file_info.lastModified().toString()
        self.icon_provider = QFileIconProvider()
        self.icon = self.icon_provider.icon(self.file_info)

    def convert_size(self) -> str:
        locale = QLocale()
        return locale.formattedDataSize(self.file_info.size())

    def get_type(self) -> str:
        if self.file_info.isFile():
            file_type = f".{self.file_info.suffix()} file"
        else:
            file_type = "Folder"
        return file_type

    def make_item(self, data: str | Path, file_path_role: int) -> QStandardItem:
        if isinstance(data, Path):
            data = str(data)
        item = QStandardItem(data)
        item.setData(self.local_path, file_path_role)
        item.setEditable(False)
        if data == self.name:
            item.setIcon(self.icon)
        return item
