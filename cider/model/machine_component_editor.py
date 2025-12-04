from PySide6.QtCore import QStringListModel

from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.model.component_editor_tab_group import ComponentEditorTabGroupModel


class MachineComponentEditorModel:
    def __init__(
        self,
        compose_manager: DockerComposeFileManager,
    ) -> None:
        self.compose_manager = compose_manager

        self.is_edit_mode = False
        self.existing_machines = QStringListModel(self.machine_editor.existing_machines)

        self.editor_model = ComponentEditorTabGroupModel(compose_manager)

    @property
    def machine_editor(self) -> MachineCreator:
        return self.compose_manager.config_manager

    @property
    def component_change_started_event(self):
        return self.compose_manager.components_change_started_event

    @property
    def component_change_finished_event(self):
        return self.compose_manager.components_change_finished_event

    def update_components(self) -> None:
        self.editor_model.update_components()
