import logging

from cider.controller.component_editor_tab_group import (
    ComponentEditorTabGroupController,
)
from cider.core.config_io import ConfigIO
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.core.worker import Worker, WorkerManager
from cider.model.machine_component_editor import MachineComponentEditorModel
from cider.view.machine_component_editor import MachineComponentEditorView
from cider.view.utils import open_widget

logger = logging.getLogger(__name__)


class MachineComponentEditorController:
    """
    Controller for propagating changes from the component list to the component tab
    groups. This also contains the progress bar for actions that take a while,
    such as selecting a machine or re-building docker services.

    Examples of changes include:

    - Re-creating the tabs when a machine is selected
    - Adding or removing tabs when a component is checked or unchecked
    """

    def __init__(
        self, model: MachineComponentEditorModel, view: MachineComponentEditorView
    ) -> None:
        self.model = model
        self.view = view

        self.worker_manager = WorkerManager()

        # Sub-controllers
        self.editor_controller = ComponentEditorTabGroupController(
            self.model.editor_model, self.view.ui.component_editor_tab_group
        )

        self.set_callbacks()

    def set_callbacks(self) -> None:
        self.model.component_change_started_event.subscribe(self.start_component_change)
        self.model.component_change_finished_event.subscribe(self.on_machine_loaded)

    # Callbacks
    def start_component_change(self) -> None:
        """
        Disables inputs and starts the progress bar when a machine is being loaded.
        """
        self.view.start_progress_bar()
        self.view.allow_inputs(False)

    def on_machine_loaded(self) -> None:
        """
        Starts a worker to update the components and re-create the tabs.
        """
        worker = Worker(self.model.update_components)
        self.worker_manager.add_worker(worker, self.update_components_from_machine)

    def update_components_from_machine(self) -> None:
        """
        Grab the latest components from the current machine and recreate the tabs.
        """
        logger.info("Updating component editor tabs")
        self.editor_controller = ComponentEditorTabGroupController(
            self.model.editor_model, self.view.ui.component_editor_tab_group
        )
        self.view.stop_progress_bar()
        self.view.allow_inputs(True)


def main():
    config_io = ConfigIO()
    script_runner = ScriptAdapter(config_io)

    docker_manager = OperateMachine(script_runner)
    machine_selector = MachineSelector(docker_manager)
    creator = MachineCreator(machine_selector)
    manager = DockerComposeFileManager(creator)

    test_model = MachineComponentEditorModel(manager)
    test_view = MachineComponentEditorView()
    controller = MachineComponentEditorController(test_model, test_view)
    test_view.show()
    return controller


if __name__ == "__main__":
    open_widget(main)
