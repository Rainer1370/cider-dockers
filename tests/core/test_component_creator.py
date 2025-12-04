import os
import shutil
from pathlib import Path
from typing import Generator

import pytest

from cider.core.component_creator import ComponentCreationData, ComponentCreator
from cider.core.config_io import ConfigIO
from cider.core.constants import PathConstants
from cider.core.yaml_parser import YamlParser


@pytest.mark.xdist_group(name="serial")
class TestComponentCreator:
    @pytest.fixture(autouse=True)
    def setup(
        self, constants: PathConstants, tmp_path: Generator[Path, None, None]
    ) -> Generator[None, None, None]:
        self.constants = constants
        config_io = ConfigIO(constants)
        self.component = ComponentCreationData(
            "test_component",
            constants,
            "/path/to/ioc_boot",
        )
        self.creator = ComponentCreator(self.component, config_io)
        self.yaml_parser = YamlParser(config_io)

        self._copy_files_being_modified(tmp_path)
        self.creator.create()

        yield

        self.creator.remove()

    def _copy_files_being_modified(self, tmp_path: Generator[Path, None, None]) -> None:
        # Copy common-services.yml
        tmp_file = tmp_path / self.component.sigray_base_common_compose_file.name
        shutil.copyfile(self.component.sigray_base_common_compose_file, tmp_file)
        self.component.sigray_base_common_compose_file = tmp_file

        # Copy compose.yml
        tmp_file = tmp_path / self.component.sigray_base_compose_file.name
        shutil.copyfile(self.component.sigray_base_compose_file, tmp_file)
        self.component.sigray_base_compose_file = tmp_file

    def test_files_are_created(self) -> None:
        files = [file.path for file in self.creator.get_files_to_create()]
        nonexistent_files = set()
        for file in files:
            if not file.exists():
                nonexistent_files.add(file)

        assert nonexistent_files == set()

    def test_ports_were_added_to_settings(self) -> None:
        settings = self.yaml_parser.config_io.load_common_settings()
        assert settings.get(self.component.ioc_port_name) is not None
        assert settings.get(self.component.telnet_port_name) is not None

    def test_component_was_added_to_compose(self) -> None:
        # If we can create the component, then it was added to compose
        component = self.yaml_parser.get_yaml_component(
            self.component.name, self.component.sigray_base_compose_file
        )

        # Check that its ports were added to the common compose file
        all_ports = component.ports
        port_strings = self.creator.yml_component.ports
        for port in port_strings:
            assert port in all_ports

    def test_scripts_have_executable_permissions(self) -> None:
        files = [file.path for file in self.creator.get_files_to_create()]
        for file in files:
            if file.suffix == ".sh":
                assert os.access(file, os.X_OK), f"{file} is not executable"

    def test_remove_removes_files_and_settings(self) -> None:
        self.creator.remove()

        # Files were removed
        files = [file.path for file in self.creator.get_files_to_create()]
        for file in files:
            assert not file.exists()

        # Settings were removed
        settings = self.creator.config_io.load_common_settings()
        assert settings.get(self.component.ioc_port_name) is None
        assert settings.get(self.component.telnet_port_name) is None

        # Service and settings were removed from compose files
        with open(self.component.sigray_base_common_compose_file, "r") as f:
            contents = f.read()

        for port in self.creator.yml_component.ports:
            assert port not in contents

        with open(self.component.sigray_base_compose_file, "r") as f:
            contents = f.read()

        self.creator.create()
        component_string = self.creator.yml_component.get_component_yml_string()
        assert component_string not in contents
