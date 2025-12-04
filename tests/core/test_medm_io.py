import shutil
from pathlib import Path
from typing import Generator

import pytest

from cider.core.constants import ComponentType, PathConstants
from cider.core.medm_io import MedmIO


class TestMedmIO:
    @pytest.fixture(autouse=True)
    def setup(self, tmp_path: Generator[Path, None, None]) -> None:
        self.medm_io = MedmIO()
        self.constants = PathConstants()

        original_medm_variation_folder = (
            self.constants.get_machine_components_folder("mx-4127") / "medm"
        )
        medm_variation_folder = tmp_path / original_medm_variation_folder.name
        shutil.copytree(original_medm_variation_folder, medm_variation_folder)

        self.medm_io.load(medm_variation_folder)

    def test_detectors_are_correct(self) -> None:
        names = {
            component_type.value
            if isinstance(component_type, ComponentType)
            else component_type
            for component_type in self.medm_io.dropdown_detectors.keys()
        }
        expected_names = {
            "andor",
            "flir",
            "shadobox",
            "photonic",
            "manta-align",
            "tucsen",
            "eiger",
        }
        assert names == expected_names

    def test_detector_string_is_correct(self) -> None:
        medm_string = self.medm_io.generate_all_detector_string(False)
        expected_string = self.medm_io.get_detector_dropdown_items_string_from_file()
        expected_string += "\n"
        assert medm_string == expected_string

    def test_add_detector_adds_to_dropdown(self) -> None:
        detector_to_add = ComponentType.MANTA_ALIGN
        self.medm_io.add_component(detector_to_add)

        self.medm_io.reload()
        assert detector_to_add in self.medm_io.dropdown_detectors

    def test_remove_detector_removes_from_dropdown(self) -> None:
        detector_to_remove = ComponentType.ANDOR
        self.medm_io.remove_component(detector_to_remove)

        self.medm_io.reload()
        assert detector_to_remove not in self.medm_io.dropdown_detectors

    def test_add_non_detector_adds_to_start_script(self) -> None:
        component_to_add = ComponentType.PXM1
        self.medm_io.add_component(component_to_add)

        assert component_to_add in self.medm_io.components_in_start_script
        assert component_to_add not in self.medm_io.dropdown_detectors

    def test_remove_non_detector_removes_it_from_start_script(self) -> None:
        component_to_remove = ComponentType.PXM1
        self.medm_io.add_component(component_to_remove)
        self.medm_io.remove_component(component_to_remove)

        assert component_to_remove not in self.medm_io.components_in_start_script

    def test_shared_files_are_handled(self) -> None:
        # Shared files' default components should actually be default components
        for shared_file in self.medm_io.template.shared_files.values():
            assert (
                shared_file.default_component
                in self.medm_io.template.default_components
            )

        all_components = self.medm_io.template.components
        removed_components = self.medm_io.remove_extra_default_components(
            all_components
        )
        assert self.medm_io.template.default_components == removed_components
