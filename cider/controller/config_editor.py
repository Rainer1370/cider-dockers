import logging

from cider.controller.component_creator import ComponentCreatorController
from cider.controller.machine_creator import MachineCreatorController
from cider.core.config_io import ConfigIO
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.model.config_editor import ConfigEditorModel
from cider.view.config_editor import ConfigEditorView
from cider.view.utils import open_widget

logger = logging.getLogger(__name__)


class ConfigEditorController:
    def __init__(self, model: ConfigEditorModel, view: ConfigEditorView) -> None:
        self.model = model
        self.view = view

        self.machine_creator_controller = MachineCreatorController(
            self.model.machine_creator_model, self.view.ui.machine_creator
        )
        self.component_creator = ComponentCreatorController(
            self.model.component_creator, self.view.ui.component_creator
        )

        self.view.set_settings(self.model.settings)

        self.set_callbacks()

    def set_callbacks(self) -> None:
        self.view.setting_name_changed.connect(self.on_setting_name_changed)
        self.view.setting_value_changed.connect(self.on_setting_value_changed)
        self.model.compose_manager.components_change_finished_event.subscribe(
            self.handle_new_data
        )

    def handle_new_data(self) -> None:
        """
        Updates the settings when a new machine is selected, or components are changed.
        """
        logger.info("Updating to current component environment variables")
        self.model.update_settings()
        self.view.set_settings(self.model.settings)

    def on_setting_name_changed(
        self, previous_setting_name: str, new_setting_name: str
    ) -> None:
        self.model.set_setting_name(previous_setting_name, new_setting_name)

    def on_setting_value_changed(self, setting_name: str, setting_value: str) -> None:
        self.model.set_setting_value(setting_name, setting_value)


def main() -> ConfigEditorController:
    config_io = ConfigIO()
    script_runner = ScriptAdapter(config_io)

    docker_manager = OperateMachine(script_runner)
    machine_selector = MachineSelector(docker_manager)
    machine_creator = MachineCreator(machine_selector)

    compose_manager = DockerComposeFileManager(machine_creator)
    model = ConfigEditorModel(compose_manager)

    view = ConfigEditorView()
    controller = ConfigEditorController(model, view)
    controller.view.show()

    return controller


if __name__ == "__main__":
    open_widget(main)
