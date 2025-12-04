from unittest.mock import Mock

import pytest
from PySide6.QtCore import Qt

from cider.controller.component_list_manager import ComponentListManagerController
from cider.core.config_io import ConfigIO
from cider.core.development_config import DevelopmentConfig, FeatureFlags
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.model.component_list_manager import ComponentListManagerModel


class TestComponentListManager:
    @pytest.fixture(autouse=True)
    def setup(self, constants):
        config_io = ConfigIO(constants)
        script_runner = ScriptAdapter(config_io)
        self.docker_manager = OperateMachine(script_runner)
        machine_selector = MachineSelector(self.docker_manager)

        self.config_manager = MachineCreator(machine_selector)
        self.manager = DockerComposeFileManager(self.config_manager)
        development_config = DevelopmentConfig(constants)
        feature_flags = FeatureFlags(development_config)
        self.model = ComponentListManagerModel(self.manager, feature_flags)
        self.test_machine = "mx-4127"
        self.test_component = "pxm1-gen2-iocs"
        self.test_item = self.model.items[self.test_component]

        self.view = Mock()
        self.controller = ComponentListManagerController(self.model, self.view)

        self.model.load_machine_settings(self.test_machine)

    def test_loading_a_machine_only_checks_its_own_components(self):
        for name in self.model.items.keys():
            if name in self.model.current_component_names:
                assert self.model.items[name].checkState() == Qt.Checked
            else:
                assert self.model.items[name].checkState() == Qt.Unchecked

    def test_checking_a_component_checks_all_its_dependencies(self):
        self.test_item.setCheckState(Qt.Checked)

        for i in range(self.test_item.rowCount()):
            assert self.test_item.child(i).checkState() == Qt.Checked

    def test_unchecking_a_component_unchecks_all_its_dependents(self):
        self.test_item.setCheckState(Qt.Checked)
        self.test_item.setCheckState(Qt.Unchecked)

        for i in range(self.test_item.rowCount()):
            assert self.test_item.child(i).checkState() == Qt.Unchecked

    def test_checking_a_component_adds_it_to_the_machine(self):
        component_to_add = "qd"
        item = self.model.items[component_to_add]
        assert component_to_add not in self.model.current_component_names

        item.setCheckState(Qt.Checked)
        assert component_to_add in self.model.current_component_names

    def test_unchecking_a_component_removes_it_from_the_machine(self):
        component_to_remove = "qd"
        item = self.model.items[component_to_remove]
        item.setCheckState(Qt.Checked)
        item.setCheckState(Qt.Unchecked)

        assert component_to_remove not in self.model.current_component_names
