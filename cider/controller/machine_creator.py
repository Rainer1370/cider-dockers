import logging

from PySide6.QtCore import QThreadPool

from cider.core.config_io import ConfigIO
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.core.worker import Worker
from cider.model.machine_creator import MachineCreatorModel
from cider.view.machine_creator import MachineCreatorView
from cider.view.utils import open_widget

logger = logging.getLogger(__name__)


class MachineCreatorController:
    """
    Controller for creating a machine config file.
    """

    def __init__(self, model: MachineCreatorModel, view: MachineCreatorView):
        self.model = model
        self.view = view

        self.thread_pool = QThreadPool()

        self.view.set_dropdown_model(self.model.existing_machines)
        self.view.set_settings_model(self.model.settings)
        self.view.set_dropdown_text(self.model.serial_number)

        self.set_callbacks()

    def set_callbacks(self) -> None:
        self.view.on_serial_number_entered(self.set_serial_number)
        self.view.on_existing_machine_selected(self.load_machine_settings)
        self.view.on_add_setting_clicked(self.add_setting)
        self.view.on_remove_setting_clicked(self.remove_setting)
        self.view.on_create_clicked(self.save_machine_settings)
        self.view.on_install_clicked(self.install_machine)

    def set_serial_number(self, serial_number: str) -> None:
        logger.info(f"User set serial number to {serial_number}")
        self.model.serial_number = serial_number
        self.view.outline_input()

    def load_machine_settings(self, serial_number: str) -> None:
        self.model.load_machine_settings(serial_number)
        self.view.outline_dropdown()

    def add_setting(self) -> None:
        self.model.add_setting()

    def remove_setting(self, index: int) -> None:
        self.model.remove_setting(index)

    def save_machine_settings(self) -> None:
        """
        Create the settings file for this machine
        """
        self.view.outline_input()
        self.view.outline_dropdown()

        # Prevent the selection from resetting when we update the dropdown model
        # and switch to the saved machine
        self.view.block_dropdown_signal(True)
        self.model.save_machine_settings()
        self.view.set_dropdown_text(self.model.serial_number)
        self.view.block_dropdown_signal(False)

    def install_machine(self) -> None:
        self.view.start_installation()

        worker = Worker(self.model.install_machine)
        worker.signals.finished.result(self.on_install_finished)
        self.thread_pool.start(worker)

        # Create missing bind mounts
        ...

    def on_install_finished(self) -> None:
        self.view.stop_installation()


def main() -> None:
    config_io = ConfigIO()
    script_runner = ScriptAdapter(config_io)
    docker_manager = OperateMachine(script_runner)
    machine_selector = MachineSelector(docker_manager)
    context = MachineCreator(machine_selector)
    test_model = MachineCreatorModel(context)
    test_view = MachineCreatorView()
    _ = MachineCreatorController(test_model, test_view)
    test_view.show()


if __name__ == "__main__":
    open_widget(main)
