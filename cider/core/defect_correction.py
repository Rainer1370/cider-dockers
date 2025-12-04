import glob
import json
import logging
import os
import shutil
from argparse import ArgumentParser
from collections import defaultdict, namedtuple
from enum import StrEnum
from pathlib import Path

import numpy as np
import PIL.Image

from cider.core.constants import BasePathConstants, ComponentType, PathConstants

logger = logging.getLogger(__name__)
constants = PathConstants()


class PixelMapSource(StrEnum):
    ALL_DEFECT_FILES_IN_CIDER = "cider"
    PIXEL_MAP = "pixel_map"
    SHADOBOX_CONFIG_FILES_REPOSITORY = "repository"
    IMAGE = "image"


class BadPixelReplacementType(StrEnum):
    """
    The replacement method that the bad pixel plugin should use. The strings are
    hard-coded to match what the plugin expects.
    Source: https://areadetector.github.io/areaDetector/ADCore/NDPluginBadPixel.html
    """

    SET = "Set"
    REPLACE = "Replace"
    MEDIAN = "Median"


Point = namedtuple("Point", "y x ")
Line = namedtuple("Line", "number start end")


class DetectorDefectCorrector:
    """
    Handles the creation of defect files for a specific detector. The defect files are
    used by the EPICS areaDetector's bad pixel plugin.

    - Pixel_Map is a small text file containing the bad pixels, rows, and columns.
    - Pixel_Map.json converts the bad pixels to the format used by the bad pixels
      plugin.
    - Pixel_Map_ID.json does the same, but makes the bad pixels very bright to help
      identify them.

    Note that this class stores its pixels in the coordinates of the json defect file,
    which starts at 0,0. On the other hand, the Pixel Map file uses coordinates
    that start at 1,1. As a result, conversions to/from Pixel Map and the json files
    requires +/- 1 offsets.

    This class converts any data into the Pixel Map format provided by shadobox.
    Note that these examples use the Pixel Map's coordinates.
        - P1,1: A bad pixel at 1,1
        - R1 1-5: Bad pixels in row 1 between columns 1 and 5 (inclusive)
        - C1 1-5: Bad pixels in column 1 between columns 1 and 5 (inclusive)
    """

    PIXEL_MAP = "Pixel_Map"
    PIXEL_MAP_ID = "Pixel_Map_ID"
    BEGIN_MARKER = "$begin"
    XIMEA_BEGIN_MARKER = "[Points]"
    BAD_PIXEL = "Bad pixels"

    def __init__(
        self,
        component: ComponentType | str,
        serial_number: str,
        constants: BasePathConstants,
    ) -> None:
        self.component = self.create_component_type(component)
        self.serial_number = serial_number
        self.constants = constants

        self.pixels: list[Point] = []
        self.columns: list[Line] = []
        self.rows: list[Line] = []
        self._all_pixels: list[Point] = []

        self._output_folder = constants.get_defect_files_folder(
            self.component, self.serial_number
        )

    @property
    def output_folder(self) -> Path:
        return self._output_folder

    @property
    def pixel_map_file(self) -> Path:
        return self.output_folder / self.PIXEL_MAP

    @property
    def json_file(self) -> Path:
        return self.pixel_map_file.with_suffix(".json")

    @property
    def json_id_file(self) -> Path:
        return (self.output_folder / self.PIXEL_MAP_ID).with_suffix(".json")

    @staticmethod
    def create_component_type(component: ComponentType | str) -> ComponentType:
        if isinstance(component, str):
            return ComponentType(component)
        else:
            return component

    def clear_current_pixels(self) -> None:
        """
        Clears the current pixels, rows, and columns.
        This is useful when we want to generate a new defect file from scratch.
        """
        self.pixels.clear()
        self.rows.clear()
        self.columns.clear()
        self._all_pixels.clear()

    def generate_defect_files(self, source_file: Path | None = None) -> None:
        """
        Convert the given source file containing bad pixels to defect json files.
        :param source_file: File with bad pixels. Can be a Pixel Map or image.
        """
        if source_file:
            self.set_pixel_map(source_file)

        self.parse_defect_map()
        self._convert_pixels_to_json()

    def set_pixel_map(self, file: Path) -> None:
        """
        Copies or generates a pixel map and saves it to this detector's output folder.
        This also creates the output folder if it doesn't exist.

        :param file: Pixel map file we want to use for this detector.
            May be a Pixel Map or image.
        """
        self.output_folder.mkdir(parents=True, exist_ok=True)

        try:
            image = PIL.Image.open(file)
            self._convert_image_to_pixel_map(image)
        except IOError:
            markers = {self.BEGIN_MARKER, self.XIMEA_BEGIN_MARKER}
            contents = file.read_text()

            if not any(marker in contents for marker in markers):
                raise TypeError("File is not a Pixel Map or an image")

            if file != self.pixel_map_file:
                shutil.copyfile(file, self.pixel_map_file)

    def _convert_image_to_pixel_map(self, image: PIL.Image) -> None:
        """
        Convert an image with bad pixels into a pixel map and save it to this class.
        :param image: Image with bad pixels set to a value of 255.
        """
        self._all_pixels = self._find_bad_pixel_coordinates_from_image(image)
        contents = self._convert_pixels_to_pixel_map_strings()
        self._create_pixel_map(contents)

    @staticmethod
    def _find_bad_pixel_coordinates_from_image(image: PIL.Image) -> list[Point]:
        """
        Gets the coordinates of all bad pixels from an image.
        Values of expected pixels are:
            Good: 0
            Bad: 255

        :param image: Image data containing bad pixels
        :return: Coordinates of the bad pixels
        """
        # Convert the image to a numpy array
        image_array = np.array(image).transpose()

        # Check where the pixel values are 255
        mask_255 = image_array == 255

        # Print the coordinates of pixels with value 255
        coordinates = np.argwhere(mask_255).tolist()
        return [Point(x, y) for x, y in coordinates]

    def _create_pixel_map(self, pixel_map_string: str) -> None:
        """
        Create or overwrite the detector's pixel map.
        :param pixel_map_string: The contents that will be written to the file
        """
        if not pixel_map_string:
            raise ValueError("No bad pixels found. Pixel map file will not be created.")

        with open(self.pixel_map_file, "w") as f:
            f.write(self.BEGIN_MARKER + "\n")
            f.write(pixel_map_string)

    def _convert_pixels_to_pixel_map_strings(self) -> str:
        """
        Create the contents of the pixel map file by converting the
        parsed pixels.
        :return: Pixel map file contents as a string
        """
        self.find_consecutive_bad_pixels()

        # Convert pixels
        contents = self._convert_coordinates_to_pixel_map_strings()

        # Convert rows and columns
        lines = self._convert_consecutive_pixels_to_pixel_map_strings(self.rows, True)
        lines.extend(
            self._convert_consecutive_pixels_to_pixel_map_strings(self.columns, False)
        )

        extra_contents = "\n".join(lines)
        if not contents:
            return extra_contents

        return contents + "\n" + extra_contents

    def _convert_coordinates_to_pixel_map_strings(self) -> str:
        """
        Converts coordinates to the format used in the pixel map file. The coordinates
        should be in the format [y,x] or [row, column].
        For example, [[0, 1], [1, 2]] will be converted to:
            P0,1
            P1,2

        :return: String with the coordinates in the pixel map format
        """
        result = "\n".join([f"P{coord.y + 1},{coord.x + 1}" for coord in self.pixels])
        return result

    def parse_defect_map(self) -> None:
        """
        Parse the defect map file, updating the list of pixels, columns, and rows
        that have bad pixels.

        Refer to :class:`DetectorDefectCorrector` for the Pixel Map format.
        """
        self.clear_current_pixels()

        with open(self.pixel_map_file, "r") as f:
            lines = f.readlines()

        begin = False

        for line in lines:
            line = line.strip()

            # Find the line before the coordinates start
            if (
                line.find(self.BEGIN_MARKER) > -1
                or line.find(self.XIMEA_BEGIN_MARKER) != -1
            ):
                begin = True
            elif begin:
                if line[0] == "P":
                    # Pixel
                    pixel = [int(val) - 1 for val in line[1:].split(",")]
                    self.pixels.append(Point(pixel[0], pixel[1]))
                elif line[0] == "C":
                    # Column
                    self.columns.append(
                        Line(
                            int(line[1:].split(" ")[0]) - 1,
                            int(line[1:].split(" ")[1].split("-")[0]) - 1,
                            int(line[1:].split(" ")[1].split("-")[1]) - 1,
                        )
                    )
                elif line[0] == "R":
                    # Row
                    self.rows.append(
                        Line(
                            int(line[1:].split(" ")[0]) - 1,
                            int(line[1:].split(" ")[1].split("-")[0]) - 1,
                            int(line[1:].split(" ")[1].split("-")[1]) - 1,
                        )
                    )
                elif line.startswith("HP="):
                    # For ximea: Get the (x,y) coordinates and subtract 1, so we use a 0
                    # index
                    point_start = 3
                    pixel = [int(val) - 1 for val in line[point_start:].split(",")]
                    self.pixels.append(Point(pixel[0], pixel[1]))

        self._update_all_pixels()

    def _update_all_pixels(self) -> None:
        """
        Updates all pixels based off of the current pixels, rows, and columns.
        """
        self._all_pixels = self.pixels.copy()

        for row in self.rows:
            for y in range(row.start, row.end + 1):
                self._all_pixels.append(Point(y, row.number))

        for column in self.columns:
            for x in range(column.start, column.end + 1):
                self._all_pixels.append(Point(column.number, x))

    def convert_json_to_pixel_map(self) -> None:
        """
        Converts a json defect file to a Pixel_Map and store it in the same folder.

        This should save space, since the Pixel_Map format stores bad rows or columns
        in one line as opposed to one section per pixel.
        """
        self.clear_current_pixels()

        with open(self.json_file, "r") as f:
            json_content = json.load(f)

        for bad_pixel in json_content[self.BAD_PIXEL]:
            pixel = bad_pixel["Pixel"]
            pixel = Point(pixel[0], pixel[1])
            self._all_pixels.append(pixel)

        pixel_map_string = self._convert_pixels_to_pixel_map_strings()
        self._create_pixel_map(pixel_map_string)

    def find_consecutive_bad_pixels(self) -> None:
        """
        Identify rows or columns that have consecutive bad pixels.
        This should help with improving readability and reducing the size of the
        pixel map file.
        """
        pixels_by_column = defaultdict(list)
        pixels_by_rows = defaultdict(list)

        # Get rows and columns
        for pixel in self._all_pixels:
            pixels_by_column[pixel.y].append(pixel.x)
            pixels_by_rows[pixel.x].append(pixel.y)

        (
            self.rows,
            leftover_pixels,
        ) = self._find_consecutive_pixels_from_list(pixels_by_rows, is_row=True)

        (
            self.columns,
            leftover_column_pixels,
        ) = self._find_consecutive_pixels_from_list(pixels_by_column)

        leftover_pixels.extend(leftover_column_pixels)
        self.pixels = self._find_unique_pixels(leftover_pixels)

    @staticmethod
    def _find_consecutive_pixels_from_list(
        data: dict[int, list[int]], is_row: bool = False
    ) -> tuple[list[Line], list[Point]]:
        """
        Find groups of consecutive pixels.
        :param data: Dictionary organizing the bad pixels by index.
        :param is_row: True if the index is a row. False if it's a column.
        :return: A list of consecutive pixels and another list of non-consecutive
            pixels.
        """
        consecutive_pixels = []
        non_consecutive_pixels = []
        sentinel = -1

        # For each index, get its bad pixels
        for index, values in data.items():
            # Use a sentinel to avoid duplicate code at the end of the list
            values_copy = values.copy()
            values_copy.sort()
            values_copy.append(sentinel)

            # These are the first and last values of the streak (running window)
            first = values_copy[0]
            last = values_copy[0]

            for i in range(1, len(values_copy)):
                current = values_copy[i]

                if is_row:
                    prev_x = index
                    prev_y = last
                else:
                    prev_x = last
                    prev_y = index

                # Store pixels until we find a non-consecutive pixel. If the last few
                # pixels are a streak of consecutive pixels, save it. If not,
                # i.e. the streak is only one pixel, save that last pixel as a
                # non-consecutive pixel. Note that the sentinel will always
                # cause the last pixel (the sentinel) to break the streak
                broke_consecutive_streak = current != last + 1
                if broke_consecutive_streak:
                    streak_has_more_than_one_pixel = first != last
                    if streak_has_more_than_one_pixel:
                        streak = Line(index, first, last)
                        consecutive_pixels.append(streak)
                    else:
                        streak = Point(prev_y, prev_x)
                        non_consecutive_pixels.append(streak)

                    # Start a new streak
                    first = current

                # Expand the streak
                last = current

        return consecutive_pixels, non_consecutive_pixels

    def _find_unique_pixels(self, leftover_pixels: list[Point]) -> list[Point]:
        """
        Removes pixels that are captured within the consecutive columns or rows.
        :param leftover_pixels: Pixels that were not initially captured by row
            and column searches. These pixels may be within a row or column range.
        :return: List of pixels that are not part of any consecutive columns or rows.
        """
        # Order the pixels for easier access to the relevant rows/columns
        rows_dict = defaultdict(list)
        for row in self.rows:
            rows_dict[row.number].append(row)

        columns_dict = defaultdict(list)
        for column in self.columns:
            columns_dict[column.number].append(column)

        # Remove leftover pixels that are in columns or rows
        unique_pixels = set()
        for pixel in leftover_pixels:
            is_unique = True

            if pixel.x in rows_dict:
                for column_range in rows_dict[pixel.x]:
                    in_range = column_range.start <= pixel.y <= column_range.end
                    if in_range:
                        is_unique = False
                        break

            if pixel.y in columns_dict:
                for row_range in columns_dict[pixel.y]:
                    in_range = row_range.start <= pixel.x <= row_range.end
                    if in_range:
                        is_unique = False
                        break

            if is_unique:
                unique_pixels.add(pixel)

        return sorted(list(unique_pixels))

    @staticmethod
    def _convert_consecutive_pixels_to_pixel_map_strings(
        data: list[Line], is_row: bool
    ) -> list[str]:
        """
        Convert a list of consecutive pixels to its pixel map format.
        Refer to :class:`DetectorDefectCorrector` for the Pixel Map format.

        :param data: List of consecutive bad pixels, with the first number being the
            index (row for rows and vice versa)and the next two numbers
            being the range.
        :param is_row: True if the index is a row. False if it's a column.
        :return: List of converted pixel map strings.
        """
        lines = []
        if is_row:
            prefix = "R"
        else:
            prefix = "C"

        for line in data:
            line = f"{prefix}{line.number + 1} {line.start + 1}-{line.end + 1}"
            lines.append(line)

        return lines

    def _convert_pixels_to_json(self) -> None:
        """
        Creates the json files for the defect correction maps (Pixel_Map.json and
        Pixel_Map_ID.json) for the bad pixel plugin.
        """
        if not any([self.pixels, self.columns, self.rows]):
            message = (
                "There are no bad pixels in this file. A defect correction file will "
                "not be generated."
            )
            logger.error(message)
            raise ValueError(message)

        if not self.columns:
            self.columns = []

        if not self.rows:
            self.rows = []

        # Median kernel is [2NX+1, 2NY+1]
        kernel_size1 = [1, 1]
        kernel_size2 = [1, 0]
        kernel_size3 = [0, 1]

        defect_correction_json = {}
        defect_identifier_json = {}
        defect_correction_json[self.BAD_PIXEL] = []
        defect_identifier_json[self.BAD_PIXEL] = []

        for pixel in self.pixels:
            json1, json2 = self._convert_pixel_to_json(pixel.y, pixel.x, kernel_size1)
            defect_correction_json[self.BAD_PIXEL].append(json1)
            defect_identifier_json[self.BAD_PIXEL].append(json2)

        for column in self.columns:
            if len(column) < 2:
                continue

            for i in range(column.start, column.end + 1):
                json1, json2 = self._convert_pixel_to_json(
                    column.number, i, kernel_size2
                )
                defect_correction_json[self.BAD_PIXEL].append(json1)
                defect_identifier_json[self.BAD_PIXEL].append(json2)

        for row in self.rows:
            if len(row) < 2:
                continue

            for i in range(row.start, row.end + 1):
                json1, json2 = self._convert_pixel_to_json(i, row.number, kernel_size3)
                defect_correction_json[self.BAD_PIXEL].append(json1)
                defect_identifier_json[self.BAD_PIXEL].append(json2)

        with open(self.json_file, "w") as f:
            f.writelines(json.dumps(defect_correction_json, indent=4, sort_keys=True))

        with open(self.json_id_file, "w") as f:
            f.writelines(json.dumps(defect_identifier_json, indent=4, sort_keys=True))

        logging.info(
            f"Generated defect correction files for {self.component.value} "
            f"with id {self.serial_number}"
        )

    def _convert_pixel_to_json(
        self, y: int, x: int, value: list[int]
    ) -> tuple[dict[str, list[int] | int], dict[str, list[int] | int]]:
        """
        Generate the json dict for correcting a bad pixel using a median replacement.
        Also generate a json dict that sets the bad pixel to max intensity for
        identifying bad pixels.

        :param y: y value of the pixel
        :param x: x value of the pixel
        :param value: The replacement value
        :return: The json dicts for correcting the pixel and identifying the pixel.
        """
        MAX_INTENSITY = 65000
        pixel_correction = {"Pixel": [y, x], BadPixelReplacementType.MEDIAN: value}
        pixel_identifier = {"Pixel": [y, x], BadPixelReplacementType.SET: MAX_INTENSITY}
        return pixel_correction, pixel_identifier

    def add_bad_pixels(self, image_path: Path) -> None:
        """
        Add additional bad pixels from an image.
        :param image_path: Path to the image with bad pixels we want to add.
        """
        self.parse_defect_map()

        image = PIL.Image.open(image_path)

        pixels = self._find_bad_pixel_coordinates_from_image(image)
        self._all_pixels.extend(pixels)
        self.find_consecutive_bad_pixels()

        contents = self._convert_pixels_to_pixel_map_strings()
        self._create_pixel_map(contents)
        self._convert_pixels_to_json()


class DefectCorrector:
    """
    Handles the creation of defect files for all CIDER components and detectors.
    """

    # TODO CS-718: Update DefectCorrector to handle andor's defect files
    components_with_defect_files = {
        ComponentType.EIGER,
        ComponentType.PHOTONIC,
        ComponentType.SHADOBOX,
        ComponentType.TUCSEN,
        ComponentType.XIMEA,
    }
    output_folder_text = "Generating all defect files in CIDER"

    def __init__(self, constants: BasePathConstants) -> None:
        self.constants = constants

    def get_all_detector_ids(self, component: ComponentType) -> set[str]:
        """
        Get the id of all detectors that have defect files.
        :param component: The component type whose detectors we want
        :return: Set of all detector ids for this component type.
        """
        folder = self.constants.get_component_defect_files_folder(component)
        if not folder.exists():
            return set()

        return set(detector_folder.name for detector_folder in folder.iterdir())

    def get_detectors(self, component: ComponentType) -> set[DetectorDefectCorrector]:
        detectors = set()
        detector_ids = self.get_all_detector_ids(component)
        for detector_id in detector_ids:
            detector = DetectorDefectCorrector(component, detector_id, self.constants)
            detectors.add(detector)

        return detectors

    def generate_all_defect_files_in_cider(self) -> None:
        """
        Generate json defect files for all detectors that have Pixel Maps.

        This is really only used when initializing the system, since CIDER only stores
        pixel maps (KB), instead of the json defect files (MB) to save space.
        """
        for component in self.components_with_defect_files:
            for detector in self.get_detectors(component):
                if detector.pixel_map_file.exists():
                    detector.generate_defect_files()
                else:
                    logger.error(
                        f"Pixel map file not found for {component.value} "
                        f"with id {detector.serial_number}"
                    )

    def generate_defect_files_from_shadobox_config_files_repo(
        self, repository_path: str
    ) -> None:
        """
        Create defect files from all branches in the shadobox_config_files repository.
        It goes through each branch, generates the defect file, and moves them to the
        output folder.
        :param repository_path: Path to the shadobox_config_files repository
        """
        # Go to config files repo
        os.chdir(repository_path)

        # Get a list of all remote branches
        branches = os.popen("git branch -r").read().split()  # nosec: B605, B607

        # Generate the defect files from each branch
        for branch in branches:
            os.system(f"git checkout {branch}")  # nosec: B605

            # Get file ending with _Pixel_Map glob
            files = glob.glob("*_Pixel_Map")
            if not files:
                continue

            pixel_map_filename = files[0]
            pixel_map_path = Path(repository_path) / pixel_map_filename
            serial_number = branch.split("/")[1]

            corrector = DetectorDefectCorrector(
                ComponentType.SHADOBOX, serial_number, self.constants
            )
            corrector.generate_defect_files(pixel_map_path)


def _create_corrector_from_inputs(
    output_folder: Path | None = None,
) -> DetectorDefectCorrector:
    detector_id = output_folder.name
    component_name = output_folder.parent.parent.name
    component = ComponentType(component_name)

    corrector = DetectorDefectCorrector(component, detector_id, constants)
    if output_folder:
        corrector._output_folder = output_folder

    return corrector


def parse_arguments_for_defect_files() -> None:
    """
    Parse command line arguments to determine which method to use to generate defect
    correction files.

    Available options are:
        - All defect files in CIDER
        - Pixel map file
        - Shadobox config files repository
        - Image with bad pixels
    """
    parser = ArgumentParser(
        description="Create defect files from a source of bad pixels."
    )
    parser.add_argument(
        "source_type",
        choices=[e.value for e in PixelMapSource],
        help="The source of the bad pixels",
    )

    args, unknown = parser.parse_known_args()
    cider_corrector = DefectCorrector(constants)

    if args.source_type == PixelMapSource.ALL_DEFECT_FILES_IN_CIDER:
        cider_corrector.generate_all_defect_files_in_cider()

    elif args.source_type == PixelMapSource.PIXEL_MAP:
        pixel_map_parser = ArgumentParser()
        pixel_map_parser.add_argument(
            "serial_number", help="Serial number of the detector"
        )
        pixel_map_parser.add_argument(
            "--pixel_map_path",
            type=Path,
            help="Path to the pixel map file for a specific shadobox or ximea detector",
            required=False,
            default=None,
        )
        pixel_map_parser.add_argument(
            "--output_folder",
            type=Path,
            help="Folder to save the defect files",
            required=False,
            default=None,
        )
        pixel_map_args = pixel_map_parser.parse_args(unknown)
        if not pixel_map_args.output_folder:
            component_name = ComponentType.SHADOBOX
        else:
            component_name = pixel_map_args.output_folder.parent.parent.name

        component = ComponentType(component_name)
        corrector = DetectorDefectCorrector(
            component, pixel_map_args.serial_number, constants
        )
        corrector.generate_defect_files(pixel_map_args.pixel_map_path)

    elif args.source_type == PixelMapSource.SHADOBOX_CONFIG_FILES_REPOSITORY:
        shadobox_parser = ArgumentParser()
        shadobox_parser.add_argument(
            "repository_path", help="Path to the shadobox_config_files repository"
        )
        shadobox_args = shadobox_parser.parse_args(unknown)
        cider_corrector.generate_defect_files_from_shadobox_config_files_repo(
            shadobox_args.repository_path
        )

    elif args.source_type == PixelMapSource.IMAGE:
        image_parser = ArgumentParser()
        image_parser.add_argument(
            "image_path", type=Path, help="Path to the image with bad pixels"
        )
        image_parser.add_argument(
            "output_folder", type=Path, help="Folder to save the defect files"
        )
        image_parser.add_argument(
            "--add",
            help="Add the bad pixels to the existing pixel map file",
            action="store_true",
        )
        image_args = image_parser.parse_args(unknown)
        corrector = _create_corrector_from_inputs(image_args.output_folder)

        if image_args.add:
            corrector.add_bad_pixels(image_args.image_path)
        else:
            corrector.set_pixel_map(image_args.image_path)

        corrector.generate_defect_files()


if __name__ == "__main__":
    parse_arguments_for_defect_files()
