import datetime
import os
from datetime import timezone
from pathlib import Path

import docker
import pytest

from cider.core.config_io import ConfigIO
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector


@pytest.mark.xdist_group(name="serial")
class TestDockerManager:
    def setup_class(self) -> None:
        self.docker_client = docker.from_env()
        self.container = "busybox"

    @pytest.fixture(autouse=True)
    def setup_method(self, constants) -> None:
        config_io = ConfigIO(constants)
        script_runner = ScriptAdapter(config_io)

        self.manager = OperateMachine(script_runner)

        machine_selector = MachineSelector(self.manager)
        machine_selector.select_machine("offline-dockers")

        machine_creator = MachineCreator(machine_selector)
        self.file_manager = DockerComposeFileManager(machine_creator)

        component = self.file_manager.machine.get_component(self.container)
        script_runner._run_script(f"docker pull {component.image}")

    def test_get_services_returns_current_machine_services(self):
        services = set(self.manager.get_services())
        expected_services = set(self.file_manager.machine.component_names)

        # Remove services with profiles
        expected_services.remove("qd-calibrate")

        # Add base machine services
        expected_services.add("archiver")

        assert services == expected_services

    @pytest.mark.skip(reason="busybox is pulled rather than built")
    def test_build_creates_an_image(self):
        self.manager.build(self.container)
        # TODO: Parse the image tag from the docker compose file
        TAG = os.getenv("TAG")
        self.docker_client.images.get(f"sigray/archiver:{TAG}")
        assert True

    def test_start_starts_the_container(self):
        current_time = datetime.datetime.now(timezone.utc)
        self.manager.start(self.container)
        is_running = self.manager.is_running(self.container)
        assert is_running

        start_time = self.manager.get_start_time(self.container)

        diff = abs(start_time - current_time)
        assert diff < datetime.timedelta(minutes=1)

    def test_stop_stops_the_container(self):
        self.manager.start(self.container)
        self.manager.stop(self.container)

        status = self.manager.get_status(self.container)
        assert status == "exited"

    def test_get_status_returns_container_status(self):
        status = self.manager.get_status(self.container)
        assert status in self.manager.statuses

    def test_get_config_returns_the_compose_config(self):
        config = self.manager.get_config(
            self.file_manager.machine.serial_number, self.container
        )
        assert "services" in config
        assert self.container in config["services"]

    def test_image_size(self) -> None:
        result = self.manager.get_image_size(self.container)
        expected_size = 4429366
        assert result.value == expected_size

    def test_save_image(self, tmpdir) -> None:
        component = self.file_manager.machine.get_component(self.container)
        result = self.manager.save(component.image, self.container, Path(tmpdir))
        file = result.value
        assert file.exists()
        assert file.name == f"{self.container}.tar"
