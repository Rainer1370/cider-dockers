import logging
import os
import re
from pathlib import Path
from typing import Dict, Set

from cider.core.config_io import ConfigIO
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.utils.environment_variable_names import EnvironmentVariableNames
from cider.core.yml_docker_component import YmlDockerComponent

logger = logging.getLogger(__name__)


class DockerComponent:
    """
    Represents a specific machine's docker service/component. Any environment variables
    in the docker service will be evaluated using the machine's settings. Also creates
    a simplified, more readable interface to the docker service's data.

    Also used to manage the docker service's lifecycle, such as building the docker
    image or creating and starting the docker container, since it has all the
    evaluated information needed to do so.
    """

    def __init__(
        self,
        yml_component: YmlDockerComponent,
        machine_name: str,
        machine_creator: MachineCreator,
        evaluated_settings: dict[str, str],
    ) -> None:
        self._yml = yml_component
        self.machine_name = machine_name
        self.machine_creator = machine_creator
        self._settings = evaluated_settings

        self.environment_variables = self.get_environment_variables()
        self.modifiable_environment_variables = (
            self.get_modifiable_environment_variables()
        )

    @property
    def _config_io(self) -> ConfigIO:
        return self._docker_manager.config_io

    @property
    def _docker_manager(self) -> OperateMachine:
        return self.machine_creator.machine_selector.operate_machine

    @property
    def unique_service_name(self) -> str:
        return self._yml.service_name

    @property
    def name(self) -> str:
        return self._yml.service_name

    @property
    def group_name(self) -> str:
        return self._yml.group_name

    @property
    def image(self) -> str:
        image = self._evaluate_variables(self._yml.image)
        return image

    @property
    def bind_mounts(self) -> dict[Path, dict[str, Path]]:
        bind_mounts = {}
        for volume in self._yml.volumes:
            paths = volume.split(":")
            source = Path(self._evaluate_variables(paths[0]))
            target = Path(self._evaluate_variables(paths[1]))
            bind_mounts[source] = {"Docker Path": target}

        return bind_mounts

    @property
    def standard_service_name(self) -> str:
        return self._yml.standard_service_name

    def __repr__(self) -> str:
        return f"{self.name} (group: {self.group_name})"

    @property
    def all_environment_variables(self) -> dict[str, str]:
        return {**self.environment_variables, **self.modifiable_environment_variables}

    def _evaluate_variables(self, text: str, use_build_args: bool = False) -> str:
        """
        Replace variables ($varname) in the given text with their values from the
        machine's environment or build args.
        Replace $VARNAME in the string with the value from self._settings.
        :param text: Text containing variables to evaluate
        :param use_build_args: If True, use the build args from the yml file
            instead of the machine's environment.
        :return: The text with variables replaced by their values.
        """

        if use_build_args:
            settings = self._yml.args
        else:
            settings = self._settings

        evaluated_str = self._config_io.evaluate_variables(text, settings)
        return evaluated_str

    @property
    def container_name(self) -> str:
        return self._yml.container_name

    @property
    def build_context(self) -> Path:
        return Path(self._evaluate_variables(self._yml.context))

    @property
    def additional_contexts(self) -> dict[str, Path] | None:
        contexts = self._yml.additional_contexts
        additional_contexts = {}
        if contexts:
            for key, value in contexts.items():
                additional_contexts[key] = Path(self._evaluate_variables(value))

        return additional_contexts

    @property
    def compose_file(self) -> Path:
        return self._yml.compose_file_path

    @property
    def dockerfile(self) -> Path:
        docker_filepath = Path(self._evaluate_variables(self._yml.dockerfile))
        if not docker_filepath.is_absolute():
            docker_filepath = self.build_context / docker_filepath

        return docker_filepath.resolve()

    @property
    def component_folder(self) -> Path:
        return self.dockerfile.parent

    @property
    def common_compose_file(self) -> Path:
        return self._yml.common_compose_file

    @property
    def startup_service_file(self) -> Path:
        return self.compose_file.parent / "service.sh"

    @property
    def build_files(self) -> set[Path]:
        """
        Get the files stored at build time and handles any additional contexts
        that are found.
        :return: List of file paths in the build context
        """
        if not self.dockerfile.exists():
            return set()

        with open(self.dockerfile, "r") as f:
            file_content = f.read()
            files = self._find_build_files(file_content)
            evaluated_paths = self._process_build_files(files)
            final_files = set(
                Path(self._evaluate_variables(p, use_build_args=True))
                for p in evaluated_paths
            )
            return final_files

    @staticmethod
    def _find_build_files(file_content: str) -> list[tuple[str, str] | str]:
        """
        This private function gets all the commands from the Dockerfile that copy or
        adds files and will return for each command the source and destination of
        the file, and deal with any additional contexts if found.
        :param file_content: The text content of the Dockerfile
        :return: A list of tuples containing the
            (additional_context/build_context, filename).
            If there is more than one match, otherwise a single string
        """
        pattern = re.compile(
            r"^(?!#)(?:COPY|ADD)(?: --(?:from=([^ ]+))*|[^ ]+)* ([^ ]+)",
            re.MULTILINE,
        )
        files = re.findall(pattern, file_content)
        return files

    def _process_build_files(self, files: list[tuple[str, str]]) -> list[Path]:
        """
        Resolve the paths in the list of paths to their absolute paths.
        The regex removes any ../ or ./ from the filename
        :param files: List of paths to resolve
        :return: List of resolved paths
        """
        absolute_files = []
        for build_context, filename in files:
            if build_context == "":
                context = self.build_context
            else:
                context = self.additional_contexts[build_context]

            # Remove wildcard for optional build files
            if filename.endswith("*"):
                filename = filename[:-1]

            # Variable substitution for filename
            if "./" in filename:
                filename = Path(filename).parts[1:]
                filename = Path(*filename)

            absolute_path_to_file = context / filename
            absolute_files.append(absolute_path_to_file)

        return absolute_files

    @property
    def run_files(self) -> set[Path]:
        return set(self.bind_mounts.keys())

    @property
    def local_autosave_folders(self) -> set[Path]:
        return self._yml.local_autosave_folders

    @property
    def local_log_folders(self) -> set[Path]:
        return self._yml.local_log_folders

    def get_variation_folder(self) -> Path:
        """
        Get the folder that stores this component's variation files (bind mounts) for
        this machine.
        :return: The machine's variation folder for this component.
        """
        machine_variation_folder = (
            self._config_io.constants.get_machine_components_folder(self.machine_name)
        )
        return machine_variation_folder / self.name

    @property
    def variations(self) -> set[str]:
        """
        Get the folder names for all the variation options for this component.
        :return: The set of all possible variation folder names
        """
        machines_folder = self._config_io.constants.MACHINE_SETTINGS_FOLDER
        variations = {
            folder.parent.parent.name
            for folder in machines_folder.rglob(f"components/{self.name}")
        }
        return variations

    def get_missing_run_files(self) -> Set[Path]:
        """
        Get a list of file and folder paths that are mounted to the container
        but do not exist on the host.
        :return: The set of missing file and folder paths
        """
        missing_files = set()
        for target in self.run_files:
            can_access = os.access(target, os.R_OK | os.W_OK)
            if can_access and not target.exists():
                missing_files.add(target)

        return missing_files

    def rebuild_docker_image(self) -> None:
        """
        Rebuild this component's docker image and then re-create its container.
        """
        logger.info(f"Building and recreate the docker container for {self.name}")
        self._docker_manager.build(self.name)
        self._docker_manager.start(self.name, recreate_container=True)

    def recreate_docker_container(self) -> None:
        """
        Re-create this component's docker container.
        """
        logger.info(f"Recreating the docker container for {self.name}")
        self._docker_manager.start(self.name, recreate_container=True)

    def stop_docker_container(self) -> None:
        """
        Stop this component's docker container.
        """
        logger.info(f"Stopping the docker container for {self.name}")
        self._docker_manager.stop(self.name)

    def get_environment_variables(self) -> Dict[str, str]:
        """
        Get the environment variables for the component.

        Will get the environment variable names with a $ eg:($TUCSEN_VARIATION) and
        replace them with the value of the matching key in machine config.

        :return: The environment variables for the component
        """
        environment = self._yml.environment
        evaluated_environment = {}

        for key, value in environment.items():
            if key == EnvironmentVariableNames.SERVER_PORT:
                unevaluated_key = value
                if unevaluated_key is not None:
                    evaluated_environment[key] = unevaluated_key
                    continue

            if not isinstance(value, str):
                value = str(value)

            evaluated_environment[key] = self._evaluate_variables(value)

        return evaluated_environment

    def get_modifiable_environment_variables(self) -> dict[str, str]:
        """
        Gets the environment variables that only the user should modify. The user should
        usually only modify the environment variables that are equal to other
        environment variables. This method gets those variables and returns a dictionary
        of them and their values.
        e.g
            {
                CAMERA_ID: $FLIR1_SERIAL
            }
        where modifiable_environment_variables will return
            {
                FLIR1_SERIAL: <value of FLIR1_SERIAL>
            }

        :return: A dictionary of environment variables that can be modified.
        """
        modifiable_environment = {}
        environment = self._yml.environment
        for key, value in environment.items():
            if str(value).startswith("$"):
                # Remove the $ from the value to get the key
                value_key = value[1:]
                modifiable_environment[value_key] = self._evaluate_variables(
                    environment[key]
                )

        return modifiable_environment

    def update_values(self, key: str, value: str) -> None:
        """
        Updates a setting in the settings dictionary and the environment variables with
        the given value.
        :param key: The setting to update.
        :param value: The value to update the setting to.
        """
        # Stops any env-list setting not in the config file with the same value from
        # being added
        common_setting = self.machine_creator.common_settings.get(key)
        if common_setting:
            # Values in common aren't evaluated usually
            common_setting_value = (
                self.machine_creator.evaluate_current_machine_variable(common_setting)
            )

            if common_setting_value == value:
                # If setting is matching to what it's default value was then remove it.
                if key in self.machine_creator.settings:
                    logger.info(
                        f"Resetting the setting: '{key}' to it's default: '{value}'"
                    )
                    self.machine_creator.settings.pop(key)
                    self.machine_creator.save_config()
                return

        logger.info(f"Updating the setting: {key} to {value}")
        self.machine_creator.settings[key] = value
        self.environment_variables[key] = value
        self.machine_creator.save_config()
