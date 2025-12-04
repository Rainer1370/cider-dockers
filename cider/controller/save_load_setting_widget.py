import logging

from cider.core.config_io import ConfigIO
from cider.core.constants import PathConstants
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.save_load_manager import SaveLoadManager
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.model.save_load_setting_widget import SaveLoadSettingModel
from cider.view.save_load_setting_widget import SaveLoadSettingView
from cider.view.utils import open_widget

logger = logging.getLogger(__name__)


class SaveSettingController:
    def __init__(self, model: SaveLoadSettingModel, view: SaveLoadSettingView):
        self.model = model
        self.view = view

        self.view.set_machines_combo_box(self.model.existing_machines)
        self.view.set_machines_combo_to_selected_machine(self.model.selected_machine)
        self.view.set_changed_component_output(self.model.changed_component_output)

        self.set_callbacks()

    def set_callbacks(self) -> None:
        self.view.on_machines_combo_box_changed(self.set_machine_to_save_to)
        self.view.on_ip_address_box_toggled(self.set_will_save_ip_address)
        self.view.on_os_version_box_toggled(self.set_will_save_os_version)
        self.view.on_usb_rules_box_toggled(self.set_will_save_usb_rules)
        self.view.on_save_all_components_box_toggled(
            self.set_will_save_load_all_components
        )
        self.view.on_save_button_clicked(self.save_settings)
        self.view.on_load_button_clicked(self.load_settings)

    def set_machine_to_save_to(self, machine: str) -> None:
        """
        Sets the destination machine, to save/load the settings to.
        :param machine: The machine to save/load the settings to.
        """
        self.model.machine_to_save_to = machine
        logger.info(f"Machine to save to set to: '{machine}'")
        self.view.set_changed_component_output(self.model.changed_component_output)

    def set_will_save_ip_address(self, value: bool) -> None:
        """
        Sets whether the IP address will be saved or not. Also toggles the load button,
        if it can load or not.
        :param value: A boolean value to set whether the IP address will be saved or
         not.
        """
        self.model.will_save_ip_address = value

        self.view.toggle_load_button(self.model.can_load())
        logger.info(f"Will save IP address set to: '{self.model.will_save_ip_address}'")

    def set_will_save_os_version(self, value: bool) -> None:
        """
        Sets whether the OS version will be saved or not. Also toggles the load button,
        if it can load or not.
        :param value: A boolean value to set whether the OS version will be saved or
         not.
        """
        self.model.will_save_os_version = value

        self.view.toggle_load_button(self.model.can_load())
        logger.info(f"Will save OS version set to: '{self.model.will_save_os_version}'")

    def set_will_save_usb_rules(self, value: bool) -> None:
        """
        Sets whether the USB rules will be saved or not. Also toggles the load button,
        if it can load or not.
        :param value: A boolean value to set whether the USB rules will be saved or not.
        """
        self.model.will_save_usb_rules = value

        self.view.toggle_load_button(self.model.can_load())
        logger.info(f"Will save USB rules set to: '{self.model.will_save_usb_rules}'")

    def set_will_save_load_all_components(self, value: bool) -> None:
        """
        Sets whether all components will be saved/loaded or not.
        :param value: A boolean value to set whether all components will be
         saved/loaded.
        """
        self.model.will_save_all_components = value

        logger.info(
            f"Will save all components set to: '{self.model.will_save_all_components}'"
        )

    def save_settings(self) -> None:
        """
        Saves the settings to the selected machine and sets the
        changed component output.
        """
        self.model.save_settings()
        self.view.set_changed_component_output(self.model.changed_component_output)

    def load_settings(self) -> None:
        """
        Loads the settings from the selected machine to the current machine, doesn't set
        the changed component output since the output will be the same as before.
        """
        self.model.load_settings()


def main():
    PathConstants()

    config_io = ConfigIO()
    script_runner = ScriptAdapter(config_io)

    operate_machine = OperateMachine(script_runner)
    machine_selector = MachineSelector(operate_machine)

    config_manager = MachineCreator(machine_selector)
    save_load_manager = SaveLoadManager(config_manager)
    model = SaveLoadSettingModel(save_load_manager)

    view = SaveLoadSettingView()

    controller = SaveSettingController(model, view)

    controller.view.show()
    return controller


if __name__ == "__main__":
    open_widget(main)
