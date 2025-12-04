from typing import List

from cider.controller.docker_component import DockerComponentController
from cider.core.config_io import ConfigIO
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.model.component_editor_tab_group import ComponentEditorTabGroupModel
from cider.view.component_editor_tab_group import ComponentEditorTabGroupView
from cider.view.utils import open_widget


class ComponentEditorTabGroupController:
    def __init__(
        self, model: ComponentEditorTabGroupModel, view: ComponentEditorTabGroupView
    ):
        self.view = view
        self.model = model

        self.editors = self.create_editors()

    def create_editors(
        self, reset_model: bool = False
    ) -> List[DockerComponentController]:
        if reset_model:
            self.model.components = self.model.create_components()

        self.view.create_tabs(self.model.names)

        editors = []
        for i in range(len(self.model.components)):
            editor = DockerComponentController(
                self.model.components[i], self.view.tabs[i]
            )
            editors.append(editor)

        return editors


def main() -> ComponentEditorTabGroupController:
    config_io = ConfigIO()
    script_runner = ScriptAdapter(config_io)
    docker_manager = OperateMachine(script_runner)
    machine_selector = MachineSelector(docker_manager)
    machine_config_manager = MachineCreator(machine_selector)
    component_list_manager = DockerComposeFileManager(machine_config_manager)
    test_model = ComponentEditorTabGroupModel(component_list_manager)

    test_view = ComponentEditorTabGroupView()
    controller = ComponentEditorTabGroupController(test_model, test_view)
    test_view.show()
    return controller


if __name__ == "__main__":
    open_widget(main)
