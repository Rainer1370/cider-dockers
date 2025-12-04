import logging
import re
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Generator

import docker
from docker import DockerClient
from docker.models.containers import Container
from docker.models.images import Image

from cider.core.config_io import ConfigIO
from cider.core.constants import BasePathConstants, PathConstants
from cider.core.docker_manager import PDockerManager
from cider.core.logger import set_up_logger
from cider.core.script_adapter import ScriptAdapter
from cider.core.utils.result import Result
from cider.core.yaml_parser import YamlParser, print_dictionary
from cider.core.yaml_reader import YamlReader

logger = logging.getLogger(__name__)


@dataclass
class BaseComposeFiles:
    base_components: Path
    base_machine: Path


class OperateMachine(PDockerManager):
    __IGNORED_ENV_VARIABLES = {"PROCSERV_CMD", "BASH_FUNC__module_raw%%"}

    def __init__(self, script_adapter: ScriptAdapter):
        self.script_adapter = script_adapter
        self.yaml_parser = YamlParser(self.script_adapter.config_io)

        self._removing_conflicting_containers = False

    @property
    def config_io(self) -> ConfigIO:
        return self.script_adapter.config_io

    @property
    def constants(self) -> BasePathConstants:
        return self.script_adapter.constants

    @property
    def yaml_reader(self) -> YamlReader:
        return self.yaml_parser.yaml_reader

    @property
    def base_files(self) -> BaseComposeFiles:
        """
        Makes the paths to the base files for the docker commands. This is a property
        in order to make sure that we use the most up to date constants when fetching
        it.
        :return: A data-class that holds the paths to the base-components and
         base-machine yml files.
        """
        base_file_directory = self.constants.get_base_machine_dir()
        base_components = base_file_directory / "compose.base-components.yml"
        base_machine = base_file_directory / "compose.base-machine.yml"

        base_files = BaseComposeFiles(base_components, base_machine)
        return base_files

    @contextmanager
    def docker_client(
        self, timeout: int | None = None
    ) -> Generator[docker.DockerClient, None, None]:
        """
        Supplies a docker client that will automatically close when the context is
        exited.
        :param timeout: Amount of seconds before the client should timeout on an
            operation. Usually used to export images.
        :return: The docker client.
        """
        if timeout:
            docker_client = docker.from_env(timeout=timeout)
        else:
            docker_client = docker.from_env()

        try:
            yield docker_client
        finally:
            docker_client.close()

    def parse_compose_result(self, config: str) -> dict[str, Any]:
        """
        Parses the result of the docker compose command.
        :param config: The result of the docker compose command as one string.
        :return: A dictionary that represents the docker compose configuration made by
         using a yaml reader
        """
        result = "\n".join(config.split("\n", maxsplit=1)[1:])
        result_yaml = self.yaml_reader.loads(result)

        return result_yaml

    def get_evaluated_environment(self, machine_serial: str) -> dict[str, str]:
        """
        Gets the evaluated environment for the machine with no nested environment
        variables.
        For example, if:
         $MACHINE -> $MACHINE_SERIAL -> mx-4127
        then $MACHINE will just be mx-4127
        :param machine_serial: The serial number of the machine to get the environment
         for.
        :return: The evaluated environment for that given machine.
        """
        environment = self.config_io.get_machine_environment(machine_serial)
        return self.evaluate_chained_variables(environment)

    def evaluate_chained_variables(self, environment: dict[str, str]) -> dict[str, str]:
        """
        Evaluates any environment variables thar aren't already innately defined.
        This is done because subprocess doesn't have the ability to chain evaluate
        environment variables. Also evaluates any environment variables that are
        commands.
        :param environment: The environment to use for evaluating any environment
         variables.
        :return: The evaluated environment with no chained nesting of environment
         variables.
        """
        evaluated_environment = environment.copy()

        for key, value in evaluated_environment.items():
            if key in self.__IGNORED_ENV_VARIABLES:
                continue

            evaluated_value = self.config_io.evaluate_variables(
                value, evaluated_environment
            )

            if re.search(r"\$+\(.+\)", value):
                stripped_command = re.sub(r"\$\((.+)\)", r"\1", evaluated_value)

                evaluated_value = self.script_adapter._run_script(
                    stripped_command, environment=evaluated_environment
                )

            evaluated_environment[key] = evaluated_value

        return evaluated_environment

    def get_compose_file_arguments(self, serial_number: str | None = None) -> str:
        """
        Gets the file arguments for the docker compose command.
        :param serial_number: The serial number of the machine to get the compose file
         for.
        :return: The file arguments for the docker compose command.
        """
        if serial_number is None:
            serial_number = self.constants.get_current_machine_name()

        machine_compose_file = self.constants.get_machine_compose_file_path(
            serial_number
        )

        base_command = f"-f {self.base_files.base_machine} -f {machine_compose_file}"

        return base_command

    def get_container_names_from_config(self, machine_serial: str) -> list[str]:
        """
        Gets the container names for the machine.
        :param machine_serial: The serial number of the machine.
        :return: A list of container names.
        """
        machine_config = self.get_config(machine_serial)
        if not machine_config:
            logger.error(f"No machine config found for {machine_config}")
            return []

        container_names = []
        for _, service_definition in self.yaml_parser.iter_services(machine_config):
            container_name = service_definition.get("container_name")
            if container_name:
                container_names.append(container_name)

        return container_names

    def get_existing_containers(self) -> list[Container]:
        """
        Get all the existing containers currently in docker.
        :return: A list of the current containers.
        """
        with self.docker_client() as client:
            return client.containers.list(all=True)

    def remove_conflicting_containers(self, machine_serial: str) -> None:
        """
        Removes any conflicting containers for the command
        :param machine_serial: The serial number of the machine to remove the
         conflicting containers for.
        """
        if self._removing_conflicting_containers:
            return

        self._removing_conflicting_containers = True

        container_names = self.get_container_names_from_config(machine_serial)
        deprecated_containers = self.get_existing_containers()

        conflicting_containers = []
        for container in deprecated_containers:
            if (
                any("epics" in tag for tag in container.image.tags)
                and container.name in container_names
            ):
                conflicting_containers.append(container.name)

        if conflicting_containers:
            logger.debug(f"Removing conflicting containers: {conflicting_containers}")
            command = f"rm -f {' '.join(conflicting_containers)}"
            self.script_adapter.docker(command)

        self._removing_conflicting_containers = False

    def run_command(
        self,
        command_args: str,
        machine_serial: str | None = None,
        base_command: str | None = None,
    ) -> str:
        """
        Runs a docker compose command with the base machines attached.
        :param command_args: The arguments to add onto the base command.
        :param machine_serial: The serial number of the machine to run the command on.
        :param base_command: The base command to use that includes the files to run the
          docker compose command on.
        :return: The output of the command.
        """
        if machine_serial is None:
            machine_serial = self.constants.get_current_machine_name()

        environment = self.get_evaluated_environment(machine_serial)
        self.remove_conflicting_containers(machine_serial)

        machine_compose_file = self.constants.get_machine_compose_file_path(
            machine_serial
        )
        if not machine_compose_file.exists():
            logger.error(f"Machine compose file not found: {machine_compose_file}")
            return ""

        if not base_command:
            base_command = self.get_compose_file_arguments(machine_serial)

        full_command = self.get_full_command(base_command, command_args)
        result = self.script_adapter.docker_compose(
            full_command, environment=environment
        )

        return result

    def start_machine(self, machine_serial: str) -> None:
        """
        Starts all the containers in a given machine.
        :param machine_serial: The serial number of the machine to start all containers
         for.
        """
        self.run_command("up -d", machine_serial)

    def start(
        self,
        container: str,
        machine_serial: str | None = None,
        recreate_container: bool = False,
    ) -> None:
        """
        Starts the container.
        :param container: The container to start.
        :param machine_serial: The serial number of the machine.
        :param recreate_container: A flag indicating whether to recreate the container,
         or not.
        """
        full_command = f"up -d {container}"
        if recreate_container:
            full_command += " --force-recreate"

        self.run_command(full_command, machine_serial)

    def stop(self, container: str, machine_serial: str | None = None) -> None:
        """
        Stops the container.
        :param container: The container to stop.
        :param machine_serial: The serial number of the machine.
        """
        self.run_command(f"stop {container}", machine_serial)

    def restart(self, container: str, machine_serial: str | None = None) -> None:
        """
        Restarts the container.
        :param container: The container to restart.
        :param machine_serial: The machine serial number.
        """
        self.run_command(f"restart {container}", machine_serial)

    def create(self, container: str, machine_serial: str | None = None) -> None:
        """
        Creates the container.
        :param container: The container to create.
        :param machine_serial: The serial number of the machine.
        """
        self.run_command(f"create {container}", machine_serial)

    def build(self, image_name: str, machine_serial: str | None = None) -> None:
        """
        Builds the docker image.
        :param image_name: The name of the image to build.
        :param machine_serial: The serial number of the machine will use the current
         if not given.
        """
        self.run_command(f"build {image_name}", machine_serial)

    def exec(self, container_name: str, command: str) -> str:
        """
        Executes a command on a container.
        :param container_name: The container to execute the command on.
        :param command: The command to execute.
        :return: The result of the command.
        """
        with self.docker_client() as client:
            container = client.containers.get(container_name)
            result = container.exec_run(command)

            if result[0] != 0:
                logger.error(result)
                return ""

            return result[1].decode("utf-8")

    def get_config(
        self, machine_serial: str | None = None, service: str | None = None
    ) -> dict[str, Any] | None:
        """
        Gets the docker compose config for the current machine.
        :param machine_serial: The serial number of the machine.
        :param service: The service to get the config or None to get the full config.
        :return: The docker compose config.
        """
        command = "config"
        if service:
            command += f" {service}"

        result = self.run_command(command, machine_serial)

        config_dict = self.parse_compose_result(result)

        return config_dict

    def get_config_from_path(
        self,
        compose_paths: list[Path] | str | Path,
        machine_serial: str | None = None,
        profile: str | None = None,
        add_base_machine: bool = True,
    ) -> dict[str, Any]:
        """
        Gets the config from a given path.
        :param compose_paths: The path to the config.
        :param machine_serial: The serial number of the machine to use as the
         environment.
        :param profile: The profile flag to use for getting configurations for certain
         services in the compose file.
        :param add_base_machine: A flag to add the base machine to the list of compose
         files to get the config for, this is standard for most machines.
        :return: The evaluated configuration from the compose files.
        """
        if isinstance(compose_paths, (str, Path)):
            compose_paths = [Path(compose_paths)]

        base_machine = self.base_files.base_machine

        has_base_machine = any(base_machine.name == file.name for file in compose_paths)
        if not has_base_machine and add_base_machine:
            compose_paths = [self.base_files.base_machine] + compose_paths

        base_command = "-f "
        base_command += " -f ".join(str(path) for path in compose_paths)

        if profile:
            base_command += f" --profile {profile}"

        result = self.run_command("config", machine_serial, base_command=base_command)

        config_dict = self.parse_compose_result(result)

        return config_dict

    def get_services(self, machine_serial: str | None = None) -> list[str]:
        """
        Gets the services in the docker compose file.
        :param machine_serial: The serial number of the machine.
        :return: The services in the docker compose file.
        """
        result = self.run_command("config --services", machine_serial)

        return result.split("\n")

    def get_status(self, container_name: str) -> str:
        """
        Gets the current status of the container.
        :param container_name: The name of the container to get the status of.
        :return: The status of the container.
        """
        with self.docker_client() as client:
            container = client.containers.get(container_name)
            return container.status

    @staticmethod
    def get_full_command(base_command: str, command_args: str) -> str:
        """
        Constructs all the arguments after the `docker compose` command prefix for the
        final command to simulate the command that is passed to the script adapter.
        :param base_command: The base command to use that includes the compose files
         to run the command on.
        :param command_args: The command arguments i.e up -d, stop, etc. telling what
         the command actually does with the files passed
        :return:
        """
        return f"{base_command} {command_args}"

    def get_container(self, container_name: str) -> Container | None:
        """
        Gets the container object for the current machine.
        :return: The container object or None if it doesn't exist.
        """
        with self.docker_client() as client:
            try:
                container = client.containers.get(container_name)
                return container
            except docker.errors.NotFound:
                logger.error(f"Container {container_name} not found.")
                return None

    def is_running(self, container_name: str) -> bool:
        """
        Checks if the container is running.
        :param container_name: The name of the container to check.
        :return: True if the container is running, False otherwise.
        """
        container = self.get_container(container_name)
        if container is None:
            return False

        return container.status == "running"

    def get_start_time(self, container_name: str) -> datetime:
        """
        Gets the start time of the container.
        :param container_name: The name of the container to get the start time for.
        :return: The start time of the container as a datetime object.
        """
        container = self.get_container(container_name)
        started_at = container.attrs["State"]["StartedAt"]
        return datetime.fromisoformat(started_at.replace("Z", "+00:00"))

    def get_finish_time(self, container_name: str) -> datetime:
        """
        Gets the finish time of the container.
        :param container_name: The name of the container to get the finish time for.
        :return: The finish time of the container as a datetime object.
        """
        container = self.get_container(container_name)
        finished_at = container.attrs["State"]["FinishedAt"]
        return datetime.fromisoformat(finished_at.replace("Z", "+00:00"))

    def tag(self, source_image: str, target_image: str) -> Result:
        """
        Adds a new tag to the source docker image.
        :param source_image: Docker image we want to tag.
        :param target_image: Name of the tag we want to add to the source docker image.
        return: Result of the operation.
        """
        with self.docker_client() as client:
            result = self.get_image(source_image, client)
            if not result.is_success():
                return result

            try:
                result.value.tag(target_image)
                return Result.Ok()
            except docker.errors.ImageNotFound:
                return Result.Fail(f"Image {source_image} not found.")

    @staticmethod
    def get_image(image_tag: str, client: DockerClient) -> Result[Image]:
        """
        Get the docker image with the specified tag.
        :param client: The client that will be used to fetch the image. This is needed
            as the returned Image class has methods that call the client so making a
            client here and closing it may cause errors for the Image methods.
        :param image_tag: The tag of the docker image we want. For example,
            sigray/iocs/shadobox:latest
        :return: Result with the image if successful.
        """
        try:
            image = client.images.get(image_tag)
            return Result.Ok(value=image)
        except docker.errors.ImageNotFound:
            return Result.Fail(f"Image {image_tag} not found.")

    def remove_tag(self, tag: str) -> Result:
        """
        Remove a tag from a docker image.
        :param tag: Full image tag. For example: sigray/pxm1:1.1.0
        :return: Result indicating success or failure.
        """
        with self.docker_client() as client:
            try:
                client.images.remove(tag)
                return Result.Ok()
            except docker.errors.ImageNotFound:
                return Result.Fail(f"Image {tag} not found.")

    def image_exists(self, image: str) -> bool:
        """
        Checks if a docker image exists.
        :param image: The image to check.
        :return: True if the image exists, False otherwise.
        """
        with self.docker_client() as client:
            result = self.get_image(image, client)
        return result.is_success()

    def get_image_file_path(
        self, filename: str, destination_folder: Path | None = None
    ) -> Path:
        """
        Gets the image file path for the exported docker image.
        :param filename: The desired name for the exported file.
        :param destination_folder: The folder to place the exported file in. By default,
            this will be the IOC_DATA folder.
        :return: The path that the exported file will be saved to.
        """
        if not destination_folder:
            destination_folder = self.constants.IOC_DATA

        file_path = destination_folder / filename
        file_path = file_path.with_suffix(".tar")

        return file_path

    def save(
        self, source_image: str, filename: str, destination_folder: Path | None = None
    ) -> Result[Path]:
        """
        Export the source docker image as a tar file.
        :param source_image: Name of the docker image we want to save.
        :param filename: Desired name for the exported file.
        :param destination_folder: Folder to place the exported file in. By default,
            this will be the IOC_DATA folder.
        :return: Result with the path to the tar file if successful.
        """
        file_path = self.get_image_file_path(filename, destination_folder)

        if file_path.exists():
            return Result.Fail(f"File {file_path} already exists.")

        destination_folder.mkdir(parents=True, exist_ok=True)
        timeout_secs = 300

        logger.info(f"Exporting the docker image {source_image}...")
        with self.docker_client(timeout_secs) as client:
            result = self.get_image_size(source_image)
            if not result.is_success():
                return Result.Fail(result.error)

            size = result.value
            progress = 0
            min_increment = 5
            next_print = min_increment

            image = self.get_image(source_image, client).value
            with open(file_path, "wb") as f:
                for chunk in image.save(named=source_image):
                    f.write(chunk)
                    progress += len(chunk)
                    percent = self._calculate_percent(progress, size)

                    # Only print every 5%
                    if int(percent) == next_print:
                        logger.info(f"Progress: {percent:.2f}%")
                        next_print += min_increment

        return Result.Ok(value=file_path)

    def get_image_size(self, image_tag: str) -> Result[int]:
        """
        Gets the size of the docker image in bytes.
        :return: The result of the operation. Value contains size of the docker image
            in bytes if it succeeded.
        """
        with self.docker_client() as client:
            result = self.get_image(image_tag, client)
            if not result.is_success():
                return Result.Fail(result.error)

            size = result.value.attrs["Size"]
            return Result.Ok(value=size)

    @staticmethod
    def _calculate_percent(current_progress: int, total_progress: int) -> float:
        """
        Calculate the progress of an operation.
        :param current_progress: The current raw amount of progress made.
        :param total_progress: The total amount of progress expected.
        :return: The progress as a percentage
        """
        percent = (current_progress / total_progress) * 100
        return percent


def main():
    set_up_logger(__name__)
    constants = PathConstants()
    config_io = ConfigIO(constants)
    adapter = ScriptAdapter(config_io)
    operate_machine = OperateMachine(adapter)
    config = operate_machine.get_config()
    print_dictionary(config)


if __name__ == "__main__":
    main()
