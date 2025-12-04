import logging
import typing
from collections import OrderedDict, namedtuple
from enum import Enum
from pathlib import Path
from typing import Dict, List

from PySide6.QtCore import QModelIndex, QUrl
from PySide6.QtGui import QDesktopServices, QStandardItemModel

from cider.core.docker_component import DockerComponent

DockerComponentMetadata = namedtuple(
    "DockerComponentMetadata", ["path", "include_button"]
)


logger = logging.getLogger(__name__)


class DockerComponentMetadataLabels(str, Enum):
    """
    Holds the keys for the metadata dictionary which hold the buttons for each of the
    entries in order to have the call the right callback function.

    This also provides more security against different spelling error, etc.
    """

    CONTAINER_NAME = "Container Name"
    IMAGE_TAG = "Image Tag"
    DOCKER_COMPOSE_FILE = "Docker Compose File"
    COMMON_DOCKER_COMPOSE_FILE = "Common Docker Compose File"
    DOCKERFILE = "Dockerfile"
    BUILD_FOLDER = "Build Folder"
    STARTUP_SERVICE_FILE = "Startup Service File"


class DockerComponentModel:
    """
    Handles the QT models and type conversions for displaying data from
    a :class:`DockerComponent`.
    """

    @staticmethod
    def open_file(file_path: str) -> None:
        """
        Open a file or folder with the default application.
        :param file_path: Path to the file we want to open
        """
        QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))

    def __init__(self, context: DockerComponent):
        self.context = context
        self.metadata = self.set_metadata()
        self.file_path_role = 1000

        # Models
        self.build_files_model = QStandardItemModel()

    @property
    def name(self) -> str:
        return self.context.name.capitalize()

    @property
    def container_name(self) -> str:
        return self.context.container_name

    @property
    def image(self) -> str:
        return self.context.image

    @property
    def build_context(self) -> str:
        return str(self.context.build_context)

    @property
    def compose_file(self) -> str:
        return str(self.context.compose_file)

    @property
    def common_compose_file(self) -> str:
        if self.context.common_compose_file.exists():
            return str(self.context.common_compose_file)
        else:
            return ""

    @property
    def dockerfile(self) -> str:
        return str(self.context.dockerfile)

    @property
    def startup_service_file(self) -> str:
        if self.context.startup_service_file.is_file():
            return str(self.context.startup_service_file)
        else:
            return ""

    @property
    def build_files(self) -> set[Path]:
        return self.context.build_files

    @property
    def bind_mounts(self) -> Dict[Path, Dict[str, Path]]:
        return self.context.bind_mounts

    @property
    def run_files(self) -> List[Path]:
        return self.context.run_files

    @property
    def variations(self) -> str:
        return self.context.variations

    @property
    def environment_variables(self) -> dict[str, str]:
        return self.context.environment_variables

    @property
    def additional_contexts(self):
        return self.context.additional_contexts

    def set_metadata(
        self,
    ) -> typing.OrderedDict[str, DockerComponentMetadata]:
        """
        Sets the metadata for the model which will be used for dynamically creating and
        assigning labels in the view. Holds information like the names and paths for
        different attributes of the service.
        :return: Ordered Dictionary of [Name of attribute, DockerComponentMetaData]
        """
        # Store the table data in a list so that the view can simply iterate through
        # this to grab all its data instead of needing to know every variable name
        return OrderedDict(
            [
                (
                    DockerComponentMetadataLabels.CONTAINER_NAME,
                    DockerComponentMetadata(self.container_name, False),
                ),
                (
                    DockerComponentMetadataLabels.IMAGE_TAG,
                    DockerComponentMetadata(self.image, False),
                ),
                (
                    DockerComponentMetadataLabels.DOCKER_COMPOSE_FILE,
                    DockerComponentMetadata(self.compose_file, True),
                ),
                (
                    DockerComponentMetadataLabels.COMMON_DOCKER_COMPOSE_FILE,
                    DockerComponentMetadata(self.common_compose_file, True),
                ),
                (
                    DockerComponentMetadataLabels.DOCKERFILE,
                    DockerComponentMetadata(self.dockerfile, True),
                ),
                (
                    DockerComponentMetadataLabels.STARTUP_SERVICE_FILE,
                    DockerComponentMetadata(self.startup_service_file, True),
                ),
                (
                    DockerComponentMetadataLabels.BUILD_FOLDER,
                    DockerComponentMetadata(self.build_context, True),
                ),
            ]
        )

    def get_file_path_from_model_index(self, index: QModelIndex) -> Path:
        """
        Gets the file path from a certain index of the file tree which is the
        item's data itself, and gets the file path by looking at a certain role,
        specified for the file path.
        :param index: The custom role for getting the file path
        :return:
        """
        file_path = index.data(self.file_path_role)
        return file_path

    def get_file_path_from_multi_file_model_index(self, index: QModelIndex) -> Path:
        file_path = index.siblingAtColumn(1).data()
        return file_path

    def rebuild_docker_image(self) -> None:
        self.context.rebuild_docker_image()

    def recreate_docker_container(self) -> None:
        self.context.recreate_docker_container()

    def update_values(self, key: str, value: str) -> None:
        self.context.update_values(key, value)
