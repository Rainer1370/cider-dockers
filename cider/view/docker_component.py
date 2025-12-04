import os
from functools import partial
from pathlib import Path
from typing import Callable, Dict, List, OrderedDict

from PySide6.QtCore import QModelIndex, Signal
from PySide6.QtWidgets import QHeaderView, QLabel, QLineEdit, QPushButton, QWidget

from cider.model.docker_component import (
    DockerComponentMetadata,
    DockerComponentMetadataLabels,
    DockerComponentModel,
)
from cider.ui.component import Ui_DockerComponent


class DockerComponentView(QWidget):
    """
    View for displaying a :class:`DockerComponent`'s data.
    """

    additional_context_buttons_clicked = Signal(str)
    env_var_changed = Signal(str, str)
    # Signal for changing the visibility of a QWidget
    change_object_visibility = Signal(QWidget)

    def __init__(self):
        super().__init__()
        self.ui = Ui_DockerComponent()
        self.ui.setupUi(self)
        self.metadata: Dict[str, QPushButton] = {}
        self.on_visibility_changed(self.toggle_visibility)

        self.ui.additional_contexts_checkbox.toggled.connect(
            lambda: self.change_object_visibility.emit(
                self.ui.additional_context_box_frame
            )
        )
        self.ui.environment_variables_checkbox.toggled.connect(
            lambda: self.change_object_visibility.emit(
                self.ui.environment_variables_scroll_area
            )
        )

        self.ui.environment_variables_scroll_area.setVisible(False)
        self.ui.environment_variables_scroll_area.resize(
            self.ui.environment_variables_scroll_area.width(), 100
        )

    def make_environment_variables_objects(
        self, label: str, value: str
    ) -> tuple[QLabel, QLineEdit]:
        """
        Creates a QLabel and QLineEdit for the environment variables
        :param label: The name of the environment variable
        :param value: The value of the environment variable
        """
        env_name = QLabel(label)
        env_value = QLineEdit()
        env_value.setText(value)
        env_value.editingFinished.connect(
            lambda value_input=env_value, name=env_name: self.env_var_changed.emit(
                name.text(), value_input.text()
            )
        )
        return env_name, env_value

    def set_environment_variables(self, env_vars: dict[str, str]) -> None:
        """
        Sets the environment variables for the service in question

        * Creates a grid for the environment variables
        * Adds name and value to the grid
        :param env_vars: A dictionary containing the name of the environment variable
            and its value
        """
        grid_layout = self.ui.environment_variables_grid
        if len(env_vars) == 0:
            # If no environment_variables are found than it will hide the display
            # and the option to toggle it back on
            self.ui.environment_variables_checkbox.setVisible(False)
            self.ui.environment_variables_frame.setVisible(False)
            return

        for i, (setting_label, setting_value) in enumerate(env_vars.items()):
            env_label, env_input = self.make_environment_variables_objects(
                setting_label, setting_value
            )

            # Allows placing 2 inputs and 2 labels in one row.
            grid_layout.addWidget(env_label, i // 2, (i % 2) * 2)
            grid_layout.addWidget(env_input, i // 2, (i % 2) * 2 + 1)

    def set_additional_contexts(self, contexts: Dict[str, Path] | None) -> None:
        """
        This sets our additional contexts which will hold the names and paths for
        any additional contexts found in the
        service

        If the length of the additional context dictionary is less than 0 it will hide
        the checkbox and the additional context frame

        * Creates a grid for additional contexts
        * Adds name, path and button to the grid
        * Links the button and the Signal for the callback function
        :param contexts: A dictionary containing the name of the additional context
            and the Path to it.
        """
        grid_layout = self.ui.additional_contexts_grid
        if contexts is not None:
            for i, (key, value) in enumerate(contexts.items()):
                label = QLabel(key)
                file_path = QLabel(str(value))

                grid_layout.addWidget(label, i, 0)
                grid_layout.addWidget(file_path, i, 1)

                button = QPushButton("Open Folder")

                if value != "":
                    grid_layout.addWidget(button, i, 2)
                    button.clicked.connect(
                        partial(self.additional_context_buttons_clicked.emit, key)
                    )
        else:
            self.ui.additional_contexts_checkbox.setVisible(False)
            self.ui.additional_context_box_frame.setVisible(False)

    def set_metadata(
        self, title: str, metadata: OrderedDict[str, DockerComponentMetadata]
    ) -> None:
        """
        This Sets our metadata or information about the service in question, this is
        used for the labels at the top of the docker component GUI.

        Here we set all the relevant data we want to display to the user, and
        add buttons and such to open folders/files if needed. We also set our own
        metadata attribute which holds a QPushButton, so we can link the callbacks to
        each of the buttons.

        :param title: Title of the service
        :param metadata: The metadata made by the DockerComponentModel
        :return:
        """
        self.ui.title.setText(title)
        grid_layout = self.ui.gridLayout

        for i, (key, value) in enumerate(metadata.items()):
            label = QLabel(key)
            file_path = QLabel(value.path)
            assert isinstance(value, DockerComponentMetadata)

            # Add to grid
            grid_layout.addWidget(label, i, 0)
            grid_layout.addWidget(file_path, i, 1)

            # Add optional button to grid
            if value.include_button:
                is_valid_path = True

                if os.path.isfile(value.path):
                    button = QPushButton("Open File")
                elif os.path.isdir(value.path):
                    button = QPushButton("Open Folder")
                else:
                    # Keep a dummy button for invalid paths, since they are referenced
                    # by the callbacks
                    button = QPushButton("This button should never show up")
                    is_valid_path = False

                self.metadata[key] = button
                if is_valid_path:
                    grid_layout.addWidget(button, i, 2)

    def set_build_tree_model(
        self, model: DockerComponentModel, header: List[str]
    ) -> None:
        """
        Sets the build_tree file viewer with all the files/folders that it finds
        from build_files.
        :param header: A list of headers that are to be displayed on the tree
        :param model: The model Component which holds the tree, build_files and the
            file_path_role
        """

        files = {}
        for file in model.build_files:
            # This dict specifies that no custom headers since it is empty
            files[file] = {}

        self.ui.build_files_tree.add_toplevel_item(header, files, model.file_path_role)

        # Make columns fit their contents
        self.ui.build_files_tree.header().setSectionResizeMode(
            0, QHeaderView.ResizeToContents
        )

    def add_bind_mounts_to_run_tree(
        self,
        bind_mounts: Dict[Path, Dict[str, Path]],
        header: List[str],
        file_path_role: int,
    ) -> None:
        self.ui.run_files_tree.add_toplevel_item(header, bind_mounts, file_path_role)

        # Make columns fit their contents
        self.ui.run_files_tree.header().setSectionResizeMode(
            0, QHeaderView.ResizeToContents
        )

    def set_title(self, title: str) -> None:
        self.ui.title.setText(title)

    def start_progress_bar(self) -> None:
        self.ui.build_button.setEnabled(False)
        self.ui.recreate_button.setEnabled(False)
        self.ui.progress_bar.setMaximum(0)

    def stop_progress_bar(self) -> None:
        self.ui.build_button.setEnabled(True)
        self.ui.recreate_button.setEnabled(True)
        self.ui.progress_bar.setMaximum(100)

    # Callbacks
    @staticmethod
    def toggle_visibility(q_object: QWidget) -> None:
        state = not q_object.isVisible()
        q_object.setVisible(state)

    def on_visibility_changed(self, slot: Callable[[QWidget], None]) -> None:
        self.change_object_visibility.connect(slot)

    def on_additional_context_folder_clicked(self, slot: Callable[[str], None]) -> None:
        self.additional_context_buttons_clicked.connect(slot)

    def on_compose_file_clicked(self, slot: Callable[[], None]) -> None:
        self.metadata[
            DockerComponentMetadataLabels.DOCKER_COMPOSE_FILE
        ].clicked.connect(slot)

    def on_common_compose_file_clicked(self, slot: Callable[[], None]) -> None:
        self.metadata[
            DockerComponentMetadataLabels.COMMON_DOCKER_COMPOSE_FILE
        ].clicked.connect(slot)

    def on_dockerfile_clicked(self, slot: Callable[[], None]) -> None:
        self.metadata[DockerComponentMetadataLabels.DOCKERFILE].clicked.connect(slot)

    def on_build_folder_clicked(self, slot: Callable[[], None]) -> None:
        self.metadata[DockerComponentMetadataLabels.BUILD_FOLDER].clicked.connect(slot)

    def on_startup_service_file_clicked(self, slot: Callable[[], None]) -> None:
        self.metadata[
            DockerComponentMetadataLabels.STARTUP_SERVICE_FILE
        ].clicked.connect(slot)

    def on_build_tree_item_double_clicked(
        self, slot: Callable[[QModelIndex], None]
    ) -> None:
        self.ui.build_files_tree.doubleClicked.connect(slot)

    def on_run_tree_item_double_clicked(
        self, slot: Callable[[QModelIndex], None]
    ) -> None:
        self.ui.run_files_tree.doubleClicked.connect(slot)

    def on_build_button_clicked(self, slot: Callable[[], None]):
        self.ui.build_button.clicked.connect(slot)

    def on_recreate_button_clicked(self, slot: Callable[[], None]):
        self.ui.recreate_button.clicked.connect(slot)
