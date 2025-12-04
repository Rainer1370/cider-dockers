import shlex
import subprocess
from pathlib import Path

import docker

from cider.core.config_io import ConfigIO
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import NullMachineSelector


class TestSigrayIocsService:
    _SYSTEMD_SERVICE_FOLDER = Path("/etc/systemd/system")
    _SERVICE_NAME = "sigray_iocs.service"

    @classmethod
    def setup_class(cls) -> None:
        config_io = ConfigIO()
        script_runner = ScriptAdapter(config_io)
        operate_machine = OperateMachine(script_runner)

        machine_selector = NullMachineSelector(operate_machine)
        machine_creator = MachineCreator(machine_selector)

        cls.manager = DockerComposeFileManager(machine_creator)

    @staticmethod
    def split_command(command: str) -> list[str]:
        return shlex.split(command)

    def test_all_machine_dockers_exist(self) -> None:
        client = docker.from_env()
        current_containers = {c.name for c in client.containers.list(all=True)}
        expected_containers = {
            c.container_name for c in self.manager.current_components
        }

        assert expected_containers.issubset(current_containers)

    def test_service_exists(self):
        service_file = self._SYSTEMD_SERVICE_FOLDER / self._SERVICE_NAME
        assert service_file.exists()

    def test_systemd_finds_service(self):
        args = self.split_command(f"systemctl status {self._SERVICE_NAME}")

        result = subprocess.run(args, capture_output=True, text=True)
        assert result.returncode == 0, (
            f"systemd cannot find {self._SERVICE_NAME}: "
            f"{result.stdout} {result.stderr}"
        )

    def test_service_is_enabled(self):
        args = self.split_command(f"systemctl is-enabled {self._SERVICE_NAME}")

        result = subprocess.run(args, capture_output=True, text=True)
        assert (
            result.returncode == 0
        ), f"{self._SERVICE_NAME} is not enabled: {result.stdout} {result.stderr}"

    def test_service_last_ran_properly(self):
        args = self.split_command(f"systemctl is-active {self._SERVICE_NAME}")

        result = subprocess.run(args, capture_output=True, text=True)
        assert result.returncode == 0, (
            f"{self._SERVICE_NAME} is in a failed state: "
            f"{result.stdout} {result.stderr}"
        )
