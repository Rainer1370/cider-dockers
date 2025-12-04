from cider.controller.component_list_manager import ComponentListManagerController
from cider.controller.config_editor import ConfigEditorController
from cider.core.config_io import ConfigIO
from cider.core.development_config import DevelopmentConfig, FeatureFlags
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.model.machine_configuration_editor import MachineConfigurationEditorModel
from cider.view.machine_configuration_editor import MachineConfigurationEditorView
from cider.view.utils import open_widget


class MachineConfigurationEditorController:
    def __init__(
        self,
        model: MachineConfigurationEditorModel,
        view: MachineConfigurationEditorView,
    ) -> None:
        self.model = model
        self.view = view

        self.config_editor = ConfigEditorController(
            self.model.config_editor, self.view.ui.config_editor
        )
        self.component_list_manager = ComponentListManagerController(
            self.model.component_list_manager, self.view.ui.machine_selector
        )

        self.set_callbacks()

    def set_callbacks(self) -> None:
        self.model.component_change_started_event.subscribe(
            self.on_component_change_started
        )
        self.model.component_change_finished_event.subscribe(
            self.on_component_change_finished
        )

    def on_component_change_started(self) -> None:
        """
        Disables inputs and starts the progress bar when a machine is being loaded.
        """
        self.view.allow_inputs(False)
        self.view.start_progress_bar()

    def on_component_change_finished(self) -> None:
        """
        Handles the machine loaded event by allowing inputs and stopping the
        progress bar.
        """
        self.view.allow_inputs(True)
        self.view.stop_progress_bar()


def main() -> MachineConfigurationEditorController:
    config_io = ConfigIO()
    script_runner = ScriptAdapter(config_io)

    docker_manager = OperateMachine(script_runner)
    machine_selector = MachineSelector(docker_manager)
    machine_creator = MachineCreator(machine_selector)
    compose_manager = DockerComposeFileManager(machine_creator)

    development_config = DevelopmentConfig(config_io.constants)
    feature_flags = FeatureFlags(development_config)

    model = MachineConfigurationEditorModel(compose_manager, feature_flags)
    view = MachineConfigurationEditorView()

    controller = MachineConfigurationEditorController(model, view)
    controller.view.show()
    return controller


if __name__ == "__main__":
    open_widget(main)
