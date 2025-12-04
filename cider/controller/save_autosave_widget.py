import logging

from cider.core.config_io import ConfigIO
from cider.core.constants import PathConstants
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.save_load_manager import SaveLoadManager
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.model.save_autosave_widget import SaveAutosaveModel
from cider.view.save_autosave_widget import SaveAutosaveView
from cider.view.utils import open_widget

logger = logging.getLogger(__name__)


class SaveAutosaveController:
    def __init__(self, model: SaveAutosaveModel, view: SaveAutosaveView):
        self.model = model
        self.view = view

        self.view.set_machine_combo_boxes(
            self.model.save_machines,
            self.model.source_machines,
            self.model.selected_machine_index,
        )
        self.view.set_component_combo_box(self.model.current_components)
        self.view.set_files(self.model.files_to_save)
        self.view.set_changed_component_output(self.model.changed_component_output)

        self.set_callbacks()

    def set_callbacks(self) -> None:
        self.view.on_source_change(self.set_source_dir)
        self.view.on_machine_to_save_to_change(self.set_machine_to_save_to)
        self.view.on_component_change(self.set_selected_component)
        self.view.file_checked.connect(self.add_remove_files_to_save)
        self.view.on_save_button_clicked(self.save_settings)

    def set_source_dir(self, source: str) -> None:
        """
        Sets the source directory/machine that will be used to copy the files to the
        selected machine to save to.
        :param source: The source directory/machine.
        """
        self.model.source_dir = source
        logger.info(f"Source set to '{self.model.source_dir}'")

        self.view.set_component_combo_box(self.model.current_components)
        self.view.set_files(self.model.files_to_save)
        self.view.set_changed_component_output(self.model.changed_component_output)
        self.view.set_save_button_enabled(self.model.can_save)

    def set_machine_to_save_to(self, machine: str) -> None:
        """
        Sets the machine that the save files will be put in.
        :param machine: The machine the save files will be put inside.
        """
        self.model.machine_to_save_to = machine
        logger.info(f"Machine to save to set to '{self.model.machine_to_save_to}'")

        self.view.set_component_combo_box(self.model.current_components)
        self.view.set_files(self.model.files_to_save)
        self.view.set_changed_component_output(self.model.changed_component_output)
        self.view.set_save_button_enabled(self.model.can_save)

    def set_selected_component(self, component: str) -> None:
        """
        Sets the selected component that the user wants to save from the source to the
        selected machine to save to.
        :param component: The component the user wants to save.
        """
        self.model.component = component
        logger.info(f"Selected component set to '{self.model.component}'")

        self.view.set_files(self.model.files_to_save)
        self.view.set_changed_component_output(self.model.changed_component_output)

    def add_remove_files_to_save(self, filename: str, checked: bool) -> None:
        """
        Adds or removes the file that was checked from the files to save set
        :param filename: The filename of the save file
        :param checked: A boolean representing if it's checked or not.
        """
        self.model.files_to_save_checked(checked, filename)
        self.view.set_changed_component_output(self.model.changed_component_output)
        logger.info(f"Files to save set to '{self.model.files_to_save}'")

    def save_settings(self) -> None:
        """
        Saves the settings with the currently selected settings in the save_data
        dataclass in the model
        """
        logger.info("Save Settings clicked")
        self.model.save_settings()
        self.view.set_changed_component_output(self.model.changed_component_output)


def main():
    PathConstants()

    config_io = ConfigIO()
    script_runner = ScriptAdapter(config_io)

    operate_machine = OperateMachine(script_runner)
    machine_selector = MachineSelector(operate_machine)

    config_manager = MachineCreator(machine_selector)
    save_load_manager = SaveLoadManager(config_manager)
    model = SaveAutosaveModel(save_load_manager)

    view = SaveAutosaveView()

    controller = SaveAutosaveController(model, view)

    controller.view.show()
    return controller


if __name__ == "__main__":
    open_widget(main)
