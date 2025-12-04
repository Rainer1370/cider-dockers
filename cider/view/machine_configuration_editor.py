from PySide6.QtWidgets import QWidget

from cider.ui.machine_configuration_editor import Ui_MachineConfigurationEditor
from cider.view.utils import open_widget


class MachineConfigurationEditorView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.ui = Ui_MachineConfigurationEditor()
        self.ui.setupUi(self)

    def allow_inputs(self, can_input: bool) -> None:
        """
        Allows inputs if can_input is True, otherwise disables inputs.
        :param can_input: A boolean value to determine if inputs should be enabled
         or disabled.
        """
        self.ui.machine_selector.setEnabled(can_input)
        self.ui.config_editor.setEnabled(can_input)

    def start_progress_bar(self) -> None:
        """
        Start the infinite progress bar.
        """
        self.ui.progress_bar.setMaximum(0)

    def stop_progress_bar(self) -> None:
        """
        Stops the infinite progress bar by setting it's maximum to 100
        """
        self.ui.progress_bar.setMaximum(100)


def main() -> MachineConfigurationEditorView:
    machine_configuration_editor = MachineConfigurationEditorView()
    machine_configuration_editor.show()
    return machine_configuration_editor


if __name__ == "__main__":
    open_widget(main)
