from pathlib import Path
from typing import Any

import pytest

from cider.core.config_io import ConfigIO
from cider.core.constants import BasePathConstants
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.core.yaml_parser import YamlParser


class TestOperateMachine:
    """
    Tests the OperateMachine class.
    """

    @pytest.fixture(autouse=True)
    def setup(self) -> None:
        config_io = ConfigIO()

        self.test_machine = "mx-4127"
        self.num_test_services = 12

        self.script_adapter = ScriptAdapter(config_io)
        self.operate_machine = OperateMachine(self.script_adapter)

    @property
    def constants(self) -> BasePathConstants:
        return self.script_adapter.constants

    @property
    def yaml_parser(self) -> YamlParser:
        return self.operate_machine.yaml_parser

    @property
    def base_machine_compose(self) -> Path:
        return self.operate_machine.base_files.base_machine

    def check_test_machine_output(
        self,
        command_args: str,
        result: dict[str, Any] | None,
        machine_serial: str | None = None,
    ) -> None:
        """
        Checks that the output of the test machine is correct.
        :param command_args: The docker compose command type arguments that were used to
         run the command.
            E.G config, up, down, etc.
        :param result: The result of the test machine.
        :param machine_serial: The machine serial number of the machine tested.
        """
        if machine_serial is None:
            machine_serial = self.constants.get_current_machine_name()

        base_command = self.operate_machine.get_compose_file_arguments(machine_serial)
        full_command = self.operate_machine.get_full_command(base_command, command_args)

        base_machine = self.operate_machine.base_files.base_machine
        machine_compose_file = self.constants.get_machine_compose_file_path(
            machine_serial
        )
        assert base_machine.exists() and machine_compose_file.exists()

        assert (
            full_command
            == f"-f {base_machine} -f {machine_compose_file} {command_args}"
        )

        assert result is not None

    def check_services(self, command_result: dict[str, Any]) -> None:
        """
        Checks that the number of services from the result of the docker compose config
        command have the correct number of expected services for the test_machine.
        :param command_result: The result of the docker compose config command.
        """
        services = command_result.get("services")
        assert services is not None

        assert len(services) == self.num_test_services

    def test_config_current_machine(self) -> None:
        """
        Checks that the config is returned correctly for the current machine.
        """
        machine_selector = MachineSelector(self.operate_machine)
        machine_creator = MachineCreator(machine_selector)
        manager = DockerComposeFileManager(machine_creator)

        current_machine_name = machine_creator.serial_number
        manager.select_machine(self.test_machine)

        result = self.operate_machine.get_config()
        self.check_test_machine_output("config", result)

        manager.select_machine(current_machine_name)

    def test_operate_machine_generates_correct_configuration(self) -> None:
        """
        Test the operate_machine method and check if the config is returned correctly.
        """
        result = self.operate_machine.get_config(machine_serial=self.test_machine)

        self.check_test_machine_output(
            "config", result, machine_serial=self.test_machine
        )
        self.check_services(result)

    def test_invalid_config(self) -> None:
        """
        Tests that when given a machine serial that does not exist, the method returns
        None.
        """
        result = self.operate_machine.get_config(machine_serial="invalid")
        assert result is None

    def test_get_config_from_path(self) -> None:
        """
        Tests that getting the config from a list of compose files works correctly.
        """
        machine_compose = self.constants.get_machine_compose_file_path(
            self.test_machine
        )

        compose_files = [self.base_machine_compose, machine_compose]
        result = self.operate_machine.get_config_from_path(
            compose_files, machine_serial=self.test_machine
        )

        self.check_test_machine_output(
            "config", result, machine_serial=self.test_machine
        )
