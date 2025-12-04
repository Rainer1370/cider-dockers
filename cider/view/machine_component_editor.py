from PySide6.QtWidgets import QWidget

from cider.ui.machine_component_editor import Ui_MachineComponentEditor


class MachineComponentEditorView(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.ui = Ui_MachineComponentEditor()
        self.ui.setupUi(self)

    def start_progress_bar(self) -> None:
        """
        Start the infinite progress bar.
        """
        self.ui.progress_bar.setMaximum(0)

    def stop_progress_bar(self) -> None:
        self.ui.progress_bar.setMaximum(100)

    def allow_inputs(self, can_input: bool) -> None:
        """
        Disables input to the component editor tab group.
        :param can_input: A boolean indicating whether the user can input.
        """
        self.ui.component_editor_tab_group.setEnabled(can_input)
