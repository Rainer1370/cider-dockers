import logging
from abc import abstractmethod
from datetime import datetime
from typing import Any, Dict, List, Protocol

import docker
import yaml

from cider.core.config_io import ConfigIO
from cider.core.script_adapter import ScriptAdapter

logger = logging.getLogger(__name__)


class PDockerManager(Protocol):
    statuses = {"restarting", "running", "paused", "exited"}

    @abstractmethod
    def start(self, container: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def stop(self, container: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def restart(self, container: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def build(self, container: str) -> None:
        raise NotImplementedError

    # @abstractmethod
    # def attach(self, container: str) -> None:
    #     ...

    @abstractmethod
    def get_services(self) -> List[str]:
        raise NotImplementedError

    @abstractmethod
    def get_status(self, container_name: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def get_config(self, args: str, machine_name: str | None = None) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def exec(self, container: str, args: str) -> str:
        raise NotImplementedError

    @abstractmethod
    def is_running(self, container: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def get_start_time(self, container_name: str) -> datetime:
        raise NotImplementedError

    @abstractmethod
    def get_finish_time(self, container_name: str) -> datetime:
        raise NotImplementedError


class OperateMachineAdapter(PDockerManager):
    """
    Python adapter for the operate_machine.sh script.
    """

    def __init__(self, config_io: ConfigIO) -> None:
        self.script_adapter = ScriptAdapter(config_io)

    def start(self, container: str) -> None:
        command = f"up -d {container} --force-recreate"
        self.script_adapter.operate_machine(command)

    def stop(self, container: str) -> None:
        command = f"stop {container}"
        self.script_adapter.operate_machine(command)

    def restart(self, container: str) -> None:
        command = f"restart {container}"
        self.script_adapter.operate_machine(command)

    def build(self, image: str) -> None:
        command = f"build {image}"
        self.script_adapter.operate_machine(command)

    def exec(self, container_name: str, command: str) -> str:
        client = docker.from_env()
        container = client.containers.get(container_name)
        result = container.exec_run(command)

        if result[0] != 0:
            logger.error(result)
        else:
            return result[1].decode("utf-8")

    def get_config(self, args: str, machine_name: str = None) -> Dict[str, Any]:
        if machine_name:
            command = f"-m {machine_name} config {args}"
        else:
            command = f"config {args}"
        result = self.script_adapter.operate_machine(command)

        # Remove the expanded docker compose command
        result = "\n".join(result.split("\n", maxsplit=1)[1:])
        result_yaml = yaml.safe_load(result)
        return result_yaml

    def get_services(self) -> List[str]:
        command = "config --services"
        result = self.script_adapter.operate_machine(command)

        # Remove newlines created by echo and remove the expanded docker compose command
        services = result.split("\n")[1:]

        return services

    def get_status(self, container_name: str) -> str:
        client = docker.from_env()
        container = client.containers.get(container_name)
        return container.status

    def is_running(self, container: str) -> bool:
        return self.get_status(container) == "running"

    def get_start_time(self, container_name: str) -> datetime:
        client = docker.from_env()
        container = client.containers.get(container_name)
        started_at = container.attrs["State"]["StartedAt"]
        return datetime.fromisoformat(started_at.replace("Z", "+00:00"))

    def get_finish_time(self, container_name: str) -> datetime:
        client = docker.from_env()
        container = client.containers.get(container_name)
        finished_at = container.attrs["State"]["FinishedAt"]
        return datetime.fromisoformat(finished_at.replace("Z", "+00:00"))
