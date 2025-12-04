import logging

from cider.core.constants import PathConstants
from cider.core.worker import Worker, WorkerManager
from cider.model.defect_file_creator import DefectFileCreatorModel
from cider.view.defect_file_creator import DefectFileCreatorView
from cider.view.utils import open_widget

logger = logging.getLogger(__name__)


class DefectFileCreatorController:
    """
    Controller for creating defect files.
    """

    def __init__(self, model: DefectFileCreatorModel, view: DefectFileCreatorView):
        self.model = model
        self.view = view

        self.set_components()

        self.worker_manager = WorkerManager()
        self.update_output_path()
        self.set_callbacks()

    def set_callbacks(self) -> None:
        """
        Set the callbacks for the view.
        """
        self.view.on_single_defect_file_clicked(self.on_single_defect_file_selected)
        self.view.on_all_defects_clicked(self.on_all_defects_selected)
        self.view.on_component_changed(self.on_component_changed)
        self.view.source_path_changed.connect(self.on_source_path_chosen)
        self.view.on_detector_serial_changed(self.on_detector_serial_changed)
        self.view.on_bad_pixels_toggled(self.on_bad_pixels_toggled)
        self.view.on_generate_defect_files_clicked(self.generate_defect_files)

    def start_progress_bar(self) -> None:
        """
        Start the progress bar in the view.
        """
        self.view.set_user_interaction_enabled(False)
        self.view.start_progress_bar()

    def stop_progress_bar(self) -> None:
        """
        Stop the progress bar in the view.
        """
        self.view.set_user_interaction_enabled(True)
        self.view.stop_progress_bar()

    def set_components(self) -> None:
        """
        Set the components in the view based on the model's valid components.
        """
        self.view.set_components(self.model.valid_component_text)

    def handle_component_defect_corrector_update(self) -> None:
        """
        Handle the update of parameters in the model and view.
        """
        self.model.update_component_defect_corrector()
        self.update_output_path()

    def update_output_path(self) -> None:
        """
        Update the output path in the model.
        """
        text = self.model.output_path

        self.view.set_output_path(text)

    def on_single_defect_file_selected(self) -> None:
        """
        Handle the event when the image radio button is selected.
        """
        self.view.show_parameters()

        self.model.all_defect_files = False
        self.update_output_path()

    def on_all_defects_selected(self) -> None:
        """
        Handle the event when the source path is chosen.
        """
        self.view.hide_parameters()

        self.model.all_defect_files = True
        self.update_output_path()

    def generate_defect_files(self) -> None:
        """
        Generate the defect files based on the current model state.
        """
        error_message = self.model.get_errors()
        if error_message:
            self.view.show_error_popup(error_message)
            return

        self.start_progress_bar()

        worker = Worker(self.model.generate_defect_files)
        worker.signals.error.connect(self.handle_worker_error)
        self.worker_manager.add_worker(worker, self.stop_progress_bar)

    def handle_worker_error(self, error_info: tuple[type, BaseException, str]) -> None:
        """
        Show an error popup with the given error information.
        :param error_info: The error information tuple containing the exception type,
         error message, and traceback.
        """
        exception_type, error_debug_message, _ = error_info
        error_message = f"Error: {exception_type.__name__} - {error_debug_message}"

        self.view.show_error_popup(error_message)

    # ------ Callbacks ------
    def on_component_changed(self, component: str) -> None:
        """
        Handle the event when the component is changed.
        :param component: The selected component.
        """
        self.model.component = component
        logger.info(f"Component changed to: {self.model.component}")

        self.handle_component_defect_corrector_update()

    def on_source_path_chosen(self, source_path: str) -> None:
        """
        Handle the event when the source path is chosen, also handles setting the
        source path in the view, if it was chosen via a file dialog.
        :param source_path: The path to the source file.
        """
        self.model.source_path = source_path
        logger.info(f"Source path changed to: {self.model.source_path}")

        valid_image_path = self.model.source_path_is_valid_image()
        self.view.set_add_bad_pixels_modifiable(valid_image_path)

        self.update_output_path()

    def on_detector_serial_changed(self, detector_serial: str) -> None:
        """
        Updates the model and output path when the detector serial is changed.
        :param detector_serial: The detector serial to update.
        """
        self.model.detector_serial = detector_serial
        logger.info(f"Detector serial set to: {self.model.detector_serial}")

        self.handle_component_defect_corrector_update()

    def on_bad_pixels_toggled(self, add_bad_pixels: bool) -> None:
        """
        Handle the event when the add bad pixels checkbox is toggled.
        :param add_bad_pixels: Whether to add bad pixels or not.
        """
        self.model.add_bad_pixels = add_bad_pixels
        logger.info(f"Add bad pixels set to: {self.model.add_bad_pixels}")


def main() -> DefectFileCreatorController:
    """
    Main function to create the defect file creator controller.
    """
    model = DefectFileCreatorModel(PathConstants())
    view = DefectFileCreatorView()
    controller = DefectFileCreatorController(model, view)

    view.show()
    return controller


if __name__ == "__main__":
    open_widget(main)
