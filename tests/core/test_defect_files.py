import copy
import json
import shutil
from pathlib import Path

import pytest
from _pytest.tmpdir import TempPathFactory

from cider.core.constants import ComponentType, PathConstants
from cider.core.defect_correction import DefectCorrector, DetectorDefectCorrector, Point


class TestDefectCorrection:
    @pytest.fixture(autouse=True)
    def setup(
        self, constants: PathConstants, tmp_path_factory: TempPathFactory
    ) -> None:
        self.constants = constants
        self.shared_tmp_folder = tmp_path_factory.mktemp("shared")

    def test_generated_defect_files_contain_the_correct_number_of_pixels_for_shadobox(
        self,
    ):
        serial_number = "L00003941"
        corrector = DetectorDefectCorrector(
            ComponentType.SHADOBOX, serial_number, self.constants
        )
        pixel_map_file = corrector.pixel_map_file
        corrector._output_folder = (
            self.shared_tmp_folder / "shadobox/defect_files" / serial_number
        )
        corrector.generate_defect_files(pixel_map_file)

        expected_num_pixels = 38244
        with open(corrector.json_file) as f:
            pixel_map = json.load(f)
            assert (
                len(pixel_map[DetectorDefectCorrector.BAD_PIXEL]) == expected_num_pixels
            )

        with open(corrector.json_id_file) as f:
            pixel_map = json.load(f)
            assert (
                len(pixel_map[DetectorDefectCorrector.BAD_PIXEL]) == expected_num_pixels
            )

    def test_generated_defect_files_contain_the_correct_number_of_pixels_for_ximea(
        self,
    ) -> None:
        corrector = DetectorDefectCorrector(ComponentType.XIMEA, "test", self.constants)
        output_folder = self.shared_tmp_folder / "ximea/defect_files/test"
        corrector._output_folder = output_folder

        pixel_map_path = self.constants.TEST_DATA_FOLDER / "Ximea_Pixel_Map"
        corrector.generate_defect_files(pixel_map_path)

        expected_num_pixels = 21
        with open(corrector.json_file) as f:
            pixel_map = json.load(f)
            assert (
                len(pixel_map[DetectorDefectCorrector.BAD_PIXEL]) == expected_num_pixels
            )

        with open(corrector.json_id_file) as f:
            pixel_map = json.load(f)
            assert (
                len(pixel_map[DetectorDefectCorrector.BAD_PIXEL]) == expected_num_pixels
            )

    def test_all_defect_files_are_generated(self) -> None:
        corrector = DefectCorrector(self.constants)
        for component in corrector.components_with_defect_files:
            tmp_folder = self.shared_tmp_folder / component.value
            defect_files_folder = self.constants.get_component_defect_files_folder(
                component
            )
            if defect_files_folder.exists():
                shutil.copytree(defect_files_folder, tmp_folder)

        pixel_maps = self.constants.DEFECT_FILE_FOLDER.rglob("**/Pixel_Map")
        detectors_with_pixel_maps = self.get_paths_relative_to_defect_files_folder(
            pixel_maps
        )
        num_detectors = len(detectors_with_pixel_maps)
        min_num_detectors = 30
        assert num_detectors >= min_num_detectors, "Pixel_Map files are missing"

        self.constants.DEFECT_FILE_FOLDER = self.shared_tmp_folder
        corrector.generate_all_defect_files_in_cider()

        defect_files = list(self.shared_tmp_folder.glob("**/Pixel_Map.json"))
        self.check_detector_file_was_generated(defect_files, detectors_with_pixel_maps)

        defect_id_files = list(self.shared_tmp_folder.glob("**/Pixel_Map_ID.json"))
        self.check_detector_file_was_generated(
            defect_id_files, detectors_with_pixel_maps
        )

    def check_detector_file_was_generated(
        self, detector_files: list[Path], expected_detectors: set[Path]
    ) -> None:
        """
        Tests that the detector files were generated.
        :param detector_files: Files that were generated.
        :param expected_detectors: Set of expected detectors that should have
            generated files.
        """
        detectors = self.get_paths_relative_to_defect_files_folder(detector_files)
        filename = detector_files[0].name
        assert (
            expected_detectors.symmetric_difference(detectors) == set()
        ), f"{filename} was not generated."

    def get_paths_relative_to_defect_files_folder(
        self, detector_files: list[Path]
    ) -> set[Path]:
        """
        Converts absolute detector paths to paths relative to the defect file folder.
        This should return component_type/serial_number for easy identification
        when debugging. For example, shadobox/L00003941.

        :param detector_files: Absolute paths to detector files.
        :return: The detector's folder relative to the defect file folder.
        """
        detectors = set()
        for file in detector_files:
            serial = file.parent
            defect_file_folder = file.parent.parent.parent
            serial_with_component_type = serial.relative_to(defect_file_folder)
            detectors.add(serial_with_component_type)

        return detectors

    def test_convert_json_to_pixel_map_generates_generates_the_correct_contents(
        self,
    ) -> None:
        serial_with_rows_and_columns = "H2606885"
        corrector = DetectorDefectCorrector(
            ComponentType.SHADOBOX, serial_with_rows_and_columns, self.constants
        )

        # Get the expected pixels
        expected_defects = copy.deepcopy(corrector)
        expected_defects.parse_defect_map()

        # Create a copy of the pixel map file
        output_folder = self.shared_tmp_folder / serial_with_rows_and_columns
        output_folder.mkdir(parents=True, exist_ok=True)

        shutil.copy(
            corrector.pixel_map_file,
            output_folder,
        )
        corrector._output_folder = output_folder

        corrector.generate_defect_files()
        corrector.convert_json_to_pixel_map()

        # Optimize the existing pixel map to match our format
        # Some existing pixel maps are not as efficient as our algorithm
        # (e.g. they have some consecutive pixels stored as individual pixels)
        expected_defects._all_pixels = expected_defects.pixels
        for line in expected_defects.rows:
            for y in range(line.start, line.end + 1):
                expected_defects._all_pixels.append(Point(y, line.number))

        for line in expected_defects.columns:
            for x in range(line.start, line.end + 1):
                expected_defects._all_pixels.append(Point(line.number, x))

        expected_defects.find_consecutive_bad_pixels()

        assert sorted(expected_defects.pixels) == sorted(corrector.pixels)
        assert sorted(expected_defects.rows) == sorted(corrector.rows)
        assert sorted(expected_defects.columns) == sorted(corrector.columns)

        content = corrector.pixel_map_file.read_text()
        assert content.count("P") == len(corrector.pixels)
        assert content.count("R") == len(corrector.rows)
        assert content.count("C") == len(corrector.columns)

    def test_generate_pixel_map_via_image(self) -> None:
        """
        Tests that the pixel map generated from an image is correct.
        """
        test_serial = "TEST_SERIAL"
        corrector = DetectorDefectCorrector(
            ComponentType.SHADOBOX, test_serial, self.constants
        )
        corrector._output_folder = (
            self.shared_tmp_folder / "shadobox/defect_files" / test_serial
        )

        image_location = self.constants.TEST_DATA_FOLDER / "test_pixel_map_image.png"
        corrector.generate_defect_files(image_location)

        expected_num_pixels = 10
        with open(corrector.json_file) as f:
            pixel_map = json.load(f)
            assert (
                len(pixel_map[DetectorDefectCorrector.BAD_PIXEL]) == expected_num_pixels
            )

        with open(corrector.json_id_file) as f:
            pixel_map = json.load(f)
            assert (
                len(pixel_map[DetectorDefectCorrector.BAD_PIXEL]) == expected_num_pixels
            )

    def test_add_bad_pixels_to_detector_from_image(self) -> None:
        """
        Tests that bad pixels can be added to a detector.
        """
        test_serial = "TEST_SERIAL"
        corrector = DetectorDefectCorrector(
            ComponentType.SHADOBOX, test_serial, self.constants
        )
        corrector._output_folder = (
            self.shared_tmp_folder / "shadobox/defect_files" / test_serial
        )

        # Create the initial pixel map
        image_location = self.constants.TEST_DATA_FOLDER / "test_pixel_map_image.png"
        corrector.generate_defect_files(image_location)

        # Add bad pixels from an image
        extra_bad_pixels_image = (
            self.constants.TEST_DATA_FOLDER / "test_add_bad_pixels_image.png"
        )
        corrector.add_bad_pixels(extra_bad_pixels_image)

        expected_num_pixels = 13
        with open(corrector.json_file) as f:
            pixel_map = json.load(f)
            assert (
                len(pixel_map[DetectorDefectCorrector.BAD_PIXEL]) == expected_num_pixels
            )

        with open(corrector.json_id_file) as f:
            pixel_map = json.load(f)
            assert (
                len(pixel_map[DetectorDefectCorrector.BAD_PIXEL]) == expected_num_pixels
            )
