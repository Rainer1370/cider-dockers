import logging
import os
import shlex
import subprocess
from pathlib import Path
from typing import Iterator, Set

from dotenv import load_dotenv

from cider.core.config_io import ConfigIO
from cider.core.constants import PathConstants

logger = logging.getLogger(__name__)


class ScriptAdapter:
    """
    Adapter for running various cider-docker bash scripts in python.
    """

    def __init__(self, config_io: ConfigIO) -> None:
        self.config_io = config_io

    @property
    def constants(self) -> PathConstants:
        return self.config_io.constants

    def _run_script(
        self, script: str, environment: dict[str, str] | None = None
    ) -> str:
        """
        Runs a bash script in a separate process. This assumes the script requires
        going into the cider root first.
        :param script: Name of the script with its arguments
        :param environment: Environment variables to use when running the script.
        :return: Text that the script printed.
        """
        os.chdir(self.constants._cider_root)

        logger.debug(f"Running script: {script}")
        args = shlex.split(script)
        try:
            result = subprocess.run(
                args, capture_output=True, shell=False, env=environment
            )  # nosec: B603
            stdout = result.stdout.decode("utf-8")
            stderr = result.stderr.decode("utf-8")
            error_code = result.returncode

            if error_code != 0:
                print(stdout)
                print(stderr)
                # TODO: Raise errors during exceptions when needed
                # raise Exception(f"Script returned error code {error_code}")

            assert os.environ.get("CIDER_REPO") is not None, (
                "CIDER environment variables are not set. "
                "Please run initialize_system.sh"
            )

            # Remove empty new lines or whitespace
            result = stdout.rstrip()

            return result
        except subprocess.CalledProcessError as e:
            logger.error(f"Error running script: {e}")
            # raise

    def docker(self, args: str, environment: dict[str, str] | None = None) -> str:
        """
        Runs the docker command.
        :param args: The arguments to pass to the docker command.
        :param environment: The environment variables to set before running the command.
        :return: The output from the command.
        """
        return self._run_script(f"docker {args}", environment=environment)

    def docker_compose(
        self, args: str, environment: dict[str, str] | None = None
    ) -> str:
        """
        Runs the docker compose command.
        :param args: Arguments to pass to the docker compose command.
        :param environment: Environment variables to set before running the command.
        :return: Output from the command.
        """
        return self._run_script(f"docker compose {args}", environment=environment)

    def load_compose_config(self, files: Set[Path]) -> str:
        """
        Get the docker compose config from a combined group of docker compose files.
        :param files: Docker compose files that we want to combine
        :return: The resulting config
        """
        # Include all profiles, which are not included by default
        command_list = ["--profile '*'"]

        for file in files:
            command_list.append(f"-f {file}")

        command_list.append("config")
        command = " ".join(command_list)

        current_machine = self.config_io.get_current_machine()
        environment = self.config_io.get_machine_environment(current_machine)

        return self.docker_compose(command, environment=environment)

    def initialize_system(self, serial_number: str) -> str:
        """
        Runs the initialize_system.sh script.
        :param serial_number: Serial number of the machine to initialize.
        :return: Output from the script.
        """
        return self._run_script(f"./scripts/initialize_system.sh {serial_number}")

    def operate_machine(self, args: str) -> str:
        """
        Runs the operate_machine.sh script, which is a docker compose wrapper for
        the current machine's compose file.
        :param args: Arguments to pass to the operate_machine.sh script.
        return: Output from the script.
        """
        return self._run_script(f"./operate_machine.sh {args}")

    def select_machine(self, serial_number: str) -> str:
        """
        Changes the currently selected machine.
        :param serial_number: Serial number of the machine to select.
        :return: Output from the script.
        """

        result = self._run_script(
            f"./scripts/select_settings.sh {serial_number} {self.constants.SETTINGS_FOLDER}"  # noqa
        )
        self.update_environment()
        return result

    def update_environment(self) -> None:
        """
        Updates the environment variables for the current process with the selected
        machine's settings.
        """
        machine_config_file = self.config_io.get_config_filepath(
            self.config_io.get_current_machine()
        )
        load_dotenv(self.constants.COMMON_SETTINGS_FILE, override=True)
        load_dotenv(machine_config_file, override=True)

    def run_bats_tests(self, args: str) -> str:
        """
        Run existing bats tests using run_test.sh.
        :param args: Arguments to pass into run_tests
        :return: Output from the tests.
        """
        return self._run_script(f"./run_test.sh {args}")

    def add_usb_rules(
        self, files: Path | list[Path] | Iterator[Path], destination: Path
    ) -> str:
        """
        Run multiple commands to copy a temporary file to the udev rules directory,
        reload the rules, and trigger the udev rules.
        :param files: A single file or list of files to copy to the
        udev rules directory.
        :param destination: Destination directory for the temporary file.
        :return: Output from the command.
        """
        if isinstance(files, Path):
            files = [files]

        files_as_string = " ".join(map(str, files))

        copy_file_command = f"cp {files_as_string} {destination}"
        reload_command = "udevadm control --reload-rules"
        trigger_command = "udevadm trigger'"

        " && ".join([copy_file_command, reload_command, trigger_command])
        self.run_with_sudo(copy_file_command)

    def run_with_sudo(self, command: str) -> None:
        """
        Run the commmand with sudo access by prompting the user for their password.
        :param command: Bash command to run.
        """
        # Notice that there are two single quotes in the command string as
        # this is needed to successfully run the command under one pkexec
        command = f"pkexec sh -c '{command}'"
        self._run_script(command)

    def set_file_permissions(self) -> None:
        """
        Set the file permissions for bind mounts that commonly have issues.
        """
        folders = [
            self.constants.IOC_DATA,
            "/data1",
        ]
        command_prefix = "chmod -R 777"
        commands = []
        for folder in folders:
            command = f"{command_prefix} {folder}"
            commands.append(command)

        command = " && ".join(commands)
        self.run_with_sudo(command)

    def get_ip_address(self) -> str:
        """
        Get the IP address of the current machine.
        :return: IP address of the machine.
        """
        return self._run_script("ip address")
