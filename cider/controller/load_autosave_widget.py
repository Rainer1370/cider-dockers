import logging

from cider.core.config_io import ConfigIO
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.save_load_manager import SaveLoadManager
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.model.load_autosave_widget import LoadAutosaveModel
from cider.view.load_autosave_widget import LoadAutosaveView
from cider.view.utils import open_widget

logger = logging.getLogger(__name__)


class LoadAutosaveController:
    def __init__(self, model: LoadAutosaveModel, view: LoadAutosaveView):
        self.model = model
        self.view = view

        self.view.set_source_combo_box(self.model.source_machines)
        self.view.set_component_combo_box(self.model.current_components)
        self.view.set_timestamps_combo_box(self.model.timestamps)
        self.view.set_machine_index(self.model.selected_machine_index)
        self.view.set_changed_component_output(self.model.changed_component_output)

        self.set_callbacks()

    def set_callbacks(self):
        self.view.file_checked.connect(self.file_checked)
        self.view.on_source_change(self.set_source_dir)
        self.view.on_component_change(self.set_component)
        self.view.on_timestamp_change(self.set_timestamp)
        self.view.on_load_button_clicked(self.load_settings)

    def set_source_dir(self, source: str) -> None:
        self.model.source_dir = source
        logging.info(f"Selected source: {source}")
        self.view.set_component_combo_box(self.model.current_components)
        self.view.set_timestamps_combo_box(self.model.timestamps)
        self.view.set_load_button_enabled(self.model.can_load)
        self.view.set_autosave_files(self.model.files_to_save)
        self.view.set_changed_component_output(self.model.changed_component_output)

    def set_component(self, component: str) -> None:
        self.model.component = component
        logging.info(f"Selected component: {component}")
        self.view.set_timestamps_combo_box(self.model.timestamps)
        self.view.set_autosave_files(self.model.files_to_save)
        self.view.set_changed_component_output(self.model.changed_component_output)

    def set_timestamp(self, timestamp: str) -> None:
        self.model.selected_timestamp = timestamp
        logging.info(f"Selected timestamp: {timestamp}")
        self.view.set_autosave_files(self.model.files_to_save)
        self.view.set_changed_component_output(self.model.changed_component_output)

    def file_checked(self, file: str, checked: bool) -> None:
        self.model.files_to_save_checked(checked, file)
        self.view.set_changed_component_output(self.model.changed_component_output)
        logging.info(f"Files to save set to: {self.model.files_to_save}")

    def load_settings(self) -> None:
        logging.info("Load Settings clicked")
        self.model.load_settings()
        self.view.set_changed_component_output(self.model.changed_component_output)


def main():
    config_io = ConfigIO()

    script_runner = ScriptAdapter(config_io)

    compose_runner = OperateMachine(script_runner)
    machine_selector = MachineSelector(compose_runner)
    config_manager = MachineCreator(machine_selector)
    save_load_manager = SaveLoadManager(config_manager)

    load_setting_model = LoadAutosaveModel(save_load_manager)
    load_setting_view = LoadAutosaveView()

    load_setting_controller = LoadAutosaveController(
        load_setting_model, load_setting_view
    )
    load_setting_controller.view.show()

    return load_setting_controller


if __name__ == "__main__":
    open_widget(main)
