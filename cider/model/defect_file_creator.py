import logging
from pathlib import Path

from PIL import Image

from cider.core.constants import BasePathConstants, ComponentType
from cider.core.defect_correction import DefectCorrector, DetectorDefectCorrector

logger = logging.getLogger(__name__)


class DefectFileCreatorModel:
    """
    Model for creating a defect file.
    """

    def __init__(self, constants: BasePathConstants) -> None:
        self.constants = constants
        self.valid_components = self.get_valid_components()
        self.supported_image_formats = self.get_supported_image_formats()

        self.all_defect_files: bool = False
        self.component: str | None = next(iter(self.valid_components), None)
        self._source_path: Path | None = None
        self.detector_serial: str | None = None
        self.add_bad_pixels: bool = False
        self.all_defect_corrector = DefectCorrector(constants)
        self.component_defect_corrector = self.create_defect_corrector()

    @property
    def output_path(self) -> str | None:
        if not self.all_defect_files and self.is_missing_parameters():
            return self.get_missing_parameters_text()

        return self.get_output_path()

    @property
    def source_path(self) -> Path | None:
        return self._source_path

    @source_path.setter
    def source_path(self, value: str) -> None:
        if not value:
            self._source_path = None
        else:
            self._source_path = Path(value)

    @property
    def valid_component_text(self) -> list[str]:
        return [component.value for component in self.valid_components]

    @staticmethod
    def get_valid_components() -> list[ComponentType]:
        """
        Returns a list of valid components that have defect files.
        :return: The list of components with defect files.
        """
        return sorted(
            DefectCorrector.components_with_defect_files, key=lambda x: x.value
        )

    @staticmethod
    def get_supported_image_formats() -> set[str]:
        """
        Returns a set of supported image formats for defect correction.
        :return: The set of supported image formats.
        """
        extensions = Image.registered_extensions()
        return {ext for ext, f in extensions.items() if f in Image.OPEN}

    def update_component_defect_corrector(self) -> None:
        """
        Updates the defect corrector with the current component and detector serial.
        """
        self.component_defect_corrector = self.create_defect_corrector()

    def create_defect_corrector(self) -> DetectorDefectCorrector | None:
        """
        Creates the appropriate defect corrector based on the current parameters.
        :return: The defect corrector instance or None if all the parameters are not
         fulfilled.
        """
        if self.is_missing_parameters():
            return None

        return DetectorDefectCorrector(
            self.component, self.detector_serial, self.constants
        )

    def is_missing_parameters(self) -> bool:
        """
        Checks if any parameters are missing, unless all defect files are selected, as
        no parameters are required in that case.
        """
        if self.all_defect_files:
            return False

        return not self.source_path or not self.detector_serial

    def source_path_is_valid_image(self) -> bool:
        """
        Checks if the source path is a valid image file.
        """
        if self.source_path is None:
            return False

        return self.source_path.suffix in self.supported_image_formats

    def get_missing_parameters_text(self) -> str:
        """
        Gets a message indicating which parameters are missing.
        :return: The message indicating missing parameters.
        """
        message = "Missing parameters:"
        missing_params = []

        if not self.source_path:
            missing_params.append("Source Path")
        if not self.detector_serial:
            missing_params.append("Detector Serial")
        all_missing_params = ", ".join(missing_params)
        message += f" {all_missing_params}."
        return message

    def get_output_path(self) -> str:
        """
        Gets the output path for the defect files based on the component and detector
        serial.
        :return: The output path for the defect files.
        """
        if self.all_defect_files:
            return self.all_defect_corrector.output_folder_text
        else:
            return str(self.component_defect_corrector.output_folder)

    def get_errors(self) -> str | None:
        """
        Detects any errors in the current parameters and returns an error message if
        there are any issues.
        :return: The error message if there are issues, otherwise None.
        """
        if not self.all_defect_files:
            if self.is_missing_parameters():
                return self.get_missing_parameters_text()
            if self.add_bad_pixels and not Path(self.output_path).exists():
                return "Cannot add bad pixels to a detector that doesn't exist."
            if not self.source_path.exists():
                return "Source path does not exist."

        return None

    def generate_defect_files(self) -> None:
        """
        Generates the defect file based on the current parameters.
        :return: The path to the generated defect file.
        """
        if self.all_defect_files:
            self.all_defect_corrector.generate_all_defect_files_in_cider()
            return

        if not self.component_defect_corrector:
            raise ValueError("Component defect corrector is not set.")

        if self.add_bad_pixels and self.source_path_is_valid_image():
            self.component_defect_corrector.add_bad_pixels(self.source_path)
        else:
            self.component_defect_corrector.generate_defect_files(self.source_path)
