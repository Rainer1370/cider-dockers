from typing import Callable

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QFileDialog, QWidget

from cider.ui.defect_file_creator import Ui_DefectFileCreator
from cider.view.error_popup import ErrorPopupWindow
from cider.view.utils import hide_layout, open_widget, setup_combobox, show_layout


class DefectFileCreatorView(QWidget):
    source_path_changed = Signal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.ui = Ui_DefectFileCreator()
        self.ui.setupUi(self)

        self.error_popup = ErrorPopupWindow(self)
        self.initialize_view()

    def initialize_view(self) -> None:
        """
        Sets the initial state of the defect file creator view, and connects local
        signals.
        """
        self.ui.image_pixel_map_radio.setChecked(True)
        setup_combobox(self.ui.component_combobox)

        self.ui.source_path_input.editing_finished_text.connect(
            self.on_source_path_chosen
        )
        self.ui.browse_button.clicked.connect(self.show_file_browser)

    def set_components(self, components: list[str]) -> None:
        """
        Sets the component dropdown box with the list of given components.
        :param components: The components to add to the drop box
        """
        self.ui.component_combobox.blockSignals(True)

        self.ui.component_combobox.clear()
        self.ui.component_combobox.addItems(components)

        self.ui.component_combobox.blockSignals(False)

    def set_add_bad_pixels_modifiable(self, enabled: bool) -> None:
        """
        Disables or enables user input on the 'add bad pixels' check box.
        :param enabled: Whether to allow inputs or not. Also sets the
        """
        self.ui.add_bad_pixels_checkbox.setEnabled(enabled)
        if not enabled:
            self.ui.add_bad_pixels_checkbox.setChecked(False)

    def hide_parameters(self) -> None:
        """
        Hides the parameters section of the defect file creator.
        """
        hide_layout(self.ui.inputs_layout)

    def show_parameters(self) -> None:
        """
        Shows the parameters section of the defect file creator.
        """
        show_layout(self.ui.inputs_layout)

    def show_file_browser(self) -> None:
        """
        Shows a file browser dialog to select the source file.
        """
        dialog = QFileDialog()

        dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
        dialog.setWindowTitle("Select Source File")
        dialog.fileSelected.connect(self.on_file_selected_via_dialog)

        dialog.exec()

    def set_source_path(self, source_path: str) -> None:
        """
        Sets the source path in the input field.
        :param source_path: The path to set in the input field.
        """
        self.ui.source_path_input.blockSignals(True)
        self.ui.source_path_input.setText(source_path)
        self.ui.source_path_input.blockSignals(False)

    def show_error_popup(self, error_message: str) -> None:
        """
        Shows the popup window with the given error message.
        :param error_message: The error message to display in the popup
        """
        self.error_popup.set_error_message(error_message)
        self.error_popup.show()

    def start_progress_bar(self) -> None:
        """
        Starts the progress bar in the defect file creator.
        """
        self.ui.progress_bar.setMaximum(0)

    def stop_progress_bar(self) -> None:
        """
        Stops the progress bar in the defect file creator.
        """
        self.ui.progress_bar.setMaximum(100)

    def set_user_interaction_enabled(self, enabled: bool) -> None:
        """
        Enables or disables all widgets in the view, except for the progress bar and
        the page frame in order to retain their colors.
        :param enabled: Whether to enable or disable user interaction.
        """
        for child in self.findChildren(QWidget):
            child.setEnabled(enabled)

        self.ui.page_frame.setEnabled(True)
        self.ui.progress_bar.setEnabled(True)

    def set_output_path(self, output_path: str) -> None:
        """
        Sets the output path label in the defect file creator.
        :param output_path: The path to set in the output label.
        """
        self.ui.generated_output_path_label.setText(output_path)

    # ------ Callbacks ------
    def on_component_changed(self, slot: Callable[[str], None]) -> None:
        self.ui.component_combobox.currentTextChanged.connect(slot)

    def on_single_defect_file_clicked(self, slot: Callable[[], None]) -> None:
        self.ui.image_pixel_map_radio.clicked.connect(slot)

    def on_all_defects_clicked(self, slot: Callable[[], None]) -> None:
        self.ui.all_defect_files_radio.clicked.connect(slot)

    def on_add_bad_pixels_toggled(self, slot: Callable[[bool], None]) -> None:
        self.ui.add_bad_pixels_checkbox.toggled.connect(slot)

    def on_file_selected_via_dialog(self, chosen_path: str) -> None:
        self.set_source_path(chosen_path)
        self.on_source_path_chosen(chosen_path)

    def on_source_path_chosen(self, chosen_path: str) -> None:
        self.source_path_changed.emit(chosen_path)

    def on_detector_serial_changed(self, slot: Callable[[str], None]) -> None:
        self.ui.detector_serial_input.editing_finished_text.connect(slot)

    def on_generate_defect_files_clicked(self, slot: Callable[[], None]) -> None:
        self.ui.generate_defect_files_button.clicked.connect(slot)

    def on_bad_pixels_toggled(self, slot: Callable[[bool], None]) -> None:
        self.ui.add_bad_pixels_checkbox.toggled.connect(slot)


def main() -> DefectFileCreatorView:
    defect_file_creator = DefectFileCreatorView()
    defect_file_creator.show()
    return defect_file_creator


if __name__ == "__main__":
    open_widget(main)
