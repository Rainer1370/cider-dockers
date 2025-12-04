import os

import pytest

from cider.core.config_io import ConfigIO
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector


class TestScriptAdapter:
    @pytest.fixture(autouse=True)
    def setup_method(self, constants) -> None:
        config_io = ConfigIO(constants)
        self.adapter = ScriptAdapter(config_io)
        self.machine_selector = MachineSelector(OperateMachine(self.adapter))
        self.machine_selector.select_machine("src-am01")
        self.test_machine = "src-am02"

    def test_select_machine_changes_the_selected_machine(self) -> None:
        assert self.test_machine != self.adapter.config_io.get_current_machine()
        self.machine_selector.select_machine(self.test_machine)
        assert self.adapter.config_io.get_current_machine() == self.test_machine

    def test_environment_is_updated_after_selecting_a_new_machine(self) -> None:
        assert self.test_machine != self.adapter.config_io.get_current_machine()
        self.machine_selector.select_machine(self.test_machine)

        assert self.adapter.config_io.get_current_machine() == self.test_machine
        assert os.environ["MACHINE"] == "source"
