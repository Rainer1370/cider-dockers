import logging

from PySide6.QtCore import QObject
from PySide6.QtGui import QStandardItem

from cider.core.config_io import ConfigIO
from cider.core.development_config import DevelopmentConfig, FeatureFlags
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.core.worker import Worker, WorkerManager
from cider.model.component_list_manager import ComponentListManagerModel
from cider.view.component_list_manager import ComponentListManagerView
from cider.view.utils import open_widget

logger = logging.getLogger(__name__)


class ComponentListManagerController(QObject):
    def __init__(
        self, model: ComponentListManagerModel, view: ComponentListManagerView
    ) -> None:
        super().__init__()
        self.model = model
        self.view = view

        self.worker_manager = WorkerManager()

        # We create the model in the controller since initializing the tree_model in the
        # model will break the itemChanged signal, since it will be done on a thread.
        self.model.create_tree_model()

        self.view.set_dropdown_model(self.model.existing_machines)
        self.view.set_tree_model(self.model.view_tree_model)

        if self.model.current_machine != "":
            self.view.set_dropdown_text(self.model.current_machine)

        self.set_callbacks()

    def set_callbacks(self) -> None:
        self.model.update_existing_machines.subscribe(self.update_existing_machines)
        self.view.on_existing_machine_selected(self.load_machine_settings)
        self.view.on_switch_toggled(self.toggle_mode)

        self.model.tree_model.itemChanged.connect(self.on_item_checked)

    # Callbacks
    def update_existing_machines(self) -> None:
        """
        Updates the list of existing machines in the dropdown, whenever a new machine
        is added to existing machines.
        """
        logger.info("Updating existing machines")

        # Read current text to set back to later.
        current_machine = self.view.get_existing_machine_current_text()

        # Block any callbacks.
        self.view.block_existing_machine_dropdown(True)
        self.model.update_machines_from_context()
        self.view.set_dropdown_model(self.model.existing_machines)

        # Reset the text to what it was before the update.
        self.view.set_dropdown_text(current_machine)
        self.view.block_existing_machine_dropdown(False)

    def load_machine_settings(self, serial_number: str) -> None:
        """
        Select the machine in a thread. Disable inputs involving the machine until
        the selection is complete.
        :param serial_number: Machine we want to switch to
        """
        logger.info(f"User selected a machine: {serial_number}")
        self.view.disable_inputs()

        self.model.compose_context.components_change_started_event.notify()

        worker = Worker(self.model.load_machine_settings, serial_number)
        self.worker_manager.add_worker(worker, self.on_machine_loaded)

    def on_machine_loaded(self) -> None:
        """
        Notifies other widgets that the machine has been loaded and enables inputs.
        """
        self.model.components_change_finished_event.notify()
        self.view.enable_inputs()

    def toggle_mode(self, is_edit_mode: bool) -> None:
        """
        Switches between view mode and edit mode.

        - In view mode, the user can only see their current components.
        - In edit mode, the user can view all available components and add or
            remove components from the current machine.

        :param is_edit_mode: If True, show the edit tree. Otherwise, show the view tree.
        """
        self.model.is_edit_mode = is_edit_mode
        if is_edit_mode:
            logger.info("User switched to Edit Mode")
            self.view.set_tree_model(self.model.tree_model)
            self.model.check_current_components()
            self.expand_current_component_groups()
        else:
            logger.info("User switched to View Mode")
            self.view.set_tree_model(self.model.view_tree_model)

    def expand_current_component_groups(self) -> None:
        for item in self.model.current_component_names:
            self.view.expand_item(self.model.items[item])

    def on_item_checked(self, item: QStandardItem) -> None:
        self.view.expand_item(item)

        self.model.components_change_started_event.notify()

        worker = Worker(self.model.update_machine_components, item)
        self.worker_manager.add_worker(
            worker, self.model.components_change_finished_event.notify
        )


def main():
    config_io = ConfigIO()
    script_runner = ScriptAdapter(config_io)
    docker_manager = OperateMachine(script_runner)
    machine_selector = MachineSelector(docker_manager)
    creator = MachineCreator(machine_selector)
    manager = DockerComposeFileManager(creator)
    development_config = DevelopmentConfig(config_io.constants)
    feature_flags = FeatureFlags(development_config)
    test_model = ComponentListManagerModel(manager, feature_flags)
    test_view = ComponentListManagerView()
    controller = ComponentListManagerController(test_model, test_view)
    test_view.show()
    return controller


if __name__ == "__main__":
    open_widget(main)
