import filecmp
import os
import subprocess
from datetime import date, datetime
from pathlib import Path

from epics import caget, caget_many

from cider.core.docker_component import DockerComponent, logger
from cider.core.docker_component_state import (
    AnodesExistState,
    DeviceConnectionState,
    DockerComponentState,
    DockerRunningState,
    RunFilesPermissionsState,
)
from cider.core.docker_manager import PDockerManager
from cider.core.save_load_manager import SaveLoadManager
from cider.core.utils.result import Result


class DockerComponentStateHandler:
    """
    Class for managing the state of a docker component. Generally checks whether
    it's properly functioning.
    """

    def __init__(self, component: DockerComponent) -> None:
        self.component = component
        self.save_manager = SaveLoadManager(component.machine_creator)
        self.save_manager.source_dir = self.save_manager.CURRENTLY_USED_SETTINGS
        self.save_manager.machine_to_save_to = component.machine_name

        states = [
            DeviceConnectionState(self),
            DockerRunningState(self),
            RunFilesPermissionsState(self),
        ]
        self.states: dict[str, DockerComponentState] = {
            state.name: state for state in states
        }

    @property
    def docker_manager(self) -> PDockerManager:
        return self.component._docker_manager

    @property
    def name(self) -> str:
        return self.component.container_name

    @property
    def bind_mounts(self) -> dict[Path, dict[str, Path]]:
        return self.component.bind_mounts

    def update_states(self) -> None:
        for state in self.states.values():
            state.update()

    @property
    def state_success(self) -> dict[str, bool]:
        success = {state.name: state.success for state in self.states.values()}
        return success

    @property
    def ioc_folders_and_extensions(self) -> list[tuple[Path, str]]:
        folder_extension = []
        for folder in self.component.local_autosave_folders:
            group = (folder, ".sav")
            folder_extension.append(group)

        for folder in self.component.local_log_folders:
            group = (folder, ".log")
            folder_extension.append(group)

        return folder_extension

    def change_state(self, state: DockerComponentState) -> None:
        """
        Change the state of one of the statuses to its next state.
        This assumes that states that can transition to each other share
        the same name.
        :param state: The state to change to.
        """
        assert state.name in self.states
        self.states[state.name] = state
        state.update()

    def check_status(self) -> bool:
        """
        Check if the docker container is healthy. This means it's fully operational.
        :return: True if the docker container is healthy. False otherwise.
        """
        self.update_states()
        unhealthy = [
            name for name, state in self.state_success.items() if state is False
        ]
        if unhealthy:
            return False

        return True

    def is_connected(self) -> Result:
        """
        Check if the underlying device is physically connected to the computer.
        :return: True if the component can be pinged, False otherwise
        """
        ip_address = ""
        environment = self.component.environment_variables
        for key in environment:
            if key.endswith("IP"):
                ip_address = environment[key]
                continue

        if not ip_address:
            message = (
                f"{self.name} does not have an IP address. "
                "Please check the docker compose file."
            )
            state = Result.Fail(message)
            return state

        res = subprocess.run(  # nosec: B603, B607
            ["ping", "-c", "1", ip_address],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        if res.returncode == 0:
            return Result.Ok()
        else:
            message = (
                f"{self.name} is not connected. "
                f"Ping result: {res.stderr.decode('utf-8')}"
            )
            state = Result.Fail(message)
            return state

    def is_running(self) -> Result:
        """
        Check if the docker container is running
        :return: True if the docker container is running, False otherwise
        """
        is_running = self.docker_manager.is_running(self.name)
        state = Result(is_running)
        return state

    def check_run_files_permissions(self) -> Result:
        """
        Check if the IOC folder has the correct permissions. This means that the IOC
        has created its bind mount folders with the correct permissions.
        :return: True if the IOC folder has the correct permissions, False otherwise.
        """
        allowable_base_path = self.save_manager.constants._cider_root
        user_run_files = [
            file
            for file in self.component.run_files
            if file.is_relative_to(allowable_base_path)
        ]
        for folder, _ in self.ioc_folders_and_extensions:
            user_run_files.append(folder)

        bad_files = set()
        for file in user_run_files:
            exists_or_has_read_write_permissions = os.access(file, os.R_OK | os.W_OK)
            if exists_or_has_read_write_permissions:
                continue

            owned_by_user = file.stat().st_uid == os.getuid()
            if not owned_by_user:
                bad_files.add(file)

        if bad_files:
            return Result.Fail(
                f"{self.name}'s permissions are wrong for the following "
                f"run files: {bad_files}"
            )

        return Result.Ok()

    def check_ioc_files_were_created(self) -> Result:
        """
        Checks whether the IOC created autosave and log files.
        :return: True state if files were created. False state otherwise.
        """
        bad_folders = set()
        for folder, extension in self.ioc_folders_and_extensions:
            files = self._get_files_in_bind_mount(folder, extension)
            if not files:
                bad_folders.add(folder)

        if bad_folders:
            return Result.Fail(
                f"{self.name}'s IOC did not create files for these bind "
                f"mounts: {bad_folders}"
            )

        return Result.Ok()

    def check_ioc_files_were_recently_created(
        self,
    ) -> Result:
        """
        Checks whether the component created a file in its bind mount recently.
        Used to check if the IOC is creating its autosave or log files correctly.

        - If the container is running, this will check if the file was created today.
        - If the container is not running, this will check if the file was created
            on the last day it ran.
        :return: StatusState indicating whether the IOC created files recently.
        """
        # If the container wasn't created, then it couldn't have created its files
        container = self.docker_manager.get_container(self.name)
        if not container:
            bad_files = [folder for folder, _ in self.ioc_folders_and_extensions]
            return Result.Fail(f"{self.name}'s container doesn't exist: {bad_files}")

        bad_files = []
        for (
            folder,
            extension,
        ) in self.ioc_folders_and_extensions:
            files = self._get_files_in_bind_mount(folder, extension)

            # Autosave updates the save file everyday, so the last date it was modified
            # is the last date the container ran.
            if self.is_running():
                today = datetime.today().date()
                expected_modify_time = today
            else:
                container_stop_date = self.docker_manager.get_finish_time(self.name)
                expected_modify_time = container_stop_date

            recently_modified = self._file_was_modified_on_date(
                files, expected_modify_time
            )
            if not recently_modified:
                bad_files.append(folder)

        if bad_files:
            return Result.Fail(
                f"{self.name}'s IOC did not recently create files in these "
                f"folders: {bad_files}"
            )

        return Result.Ok()

    def _get_files_in_bind_mount(self, folder: Path, file_extension: str) -> set[Path]:
        """
        Get all files ending with a specific file extension from the component's
            bind mounts.
        :param folder: The bind mount folder we want to iterate on.
            This can be a parent of the bind mount
            (e.g. iocInfo will return files in for bind mount iocInfo/mcdaq).
        :param file_extension: We only want files ending with this extension.
        :return: Files with the given extension in the bind mount folder.
        """

        # If the component has multiple folders, we need to check if the IOC
        # is enabled.
        ioc_name = folder.parent.name
        ioc_is_enabled = self.ioc_is_enabled(ioc_name)
        if not ioc_is_enabled:
            return set()

        files = set(folder.glob("*" + file_extension))
        return files

    def ioc_is_enabled(self, name: str) -> bool:
        """
        Return true if the docker service has the IOC enabled. This generally applies
        to dockers that either:
            - Run multiple IOCs (e.g. tucsen, mcdaq, flir)
            - Toggles between two IOCs (e.g. shadobox_simulated)

        :param name: Name of the IOC to check.
        :return: True if the IOC is enabled, False otherwise.
        """
        if name == self.name:
            logger.debug(f"{self.name} is the IOC itself, so it is enabled.")
            return True

        ioc_to_env_var = {
            "mcdaq-etc": "HAS_MCDAQ_ETC",
            "shadobox_simulated": "START_SIMDET",
        }
        variable = ioc_to_env_var.get(name)
        if not variable:
            return True

        is_enabled = self.component.environment_variables.get(variable)
        if is_enabled:
            return True

        return False

    @staticmethod
    def _file_was_modified_on_date(files: set[Path], reference_date: date) -> bool:
        """
        Check if a file was modified on a specific date.
        :param files: Files to check
        :param reference_date: The file should be created on this date.
        :return: True if a file created on the reference date. False otherwise.
        """
        for file in files:
            file_modified_date = datetime.fromtimestamp(file.stat().st_mtime).date()

            if file_modified_date == reference_date:
                return True

        return False

    def set_file_permissions(self) -> None:
        """
        Set the permissions of the files in the bind mounts.
        """
        self.component.machine_creator.script_runner.set_file_permissions()

    def autosave_pvs_match_ioc(self) -> Result:
        """
        Check if the autosave PVs are correct. This means the autosave PVs connect
        to the actual PVs that the IOC is using.
        :return: True if the autosave PVs are correct. False otherwise.
        """
        sample_pvs = self.save_manager.get_sample_pv_for_each_db(self.component.name)
        if not sample_pvs:
            return Result.Fail(f"No sample PVs found for {self.name}.")

        pv_list = list(sample_pvs)
        result = caget_many(pv_list)
        failed_pvs = [pv for pv, value in zip(pv_list, result) if value is None]

        if failed_pvs != []:
            return Result.Fail(f"Failed to read PVs for {self.name}: {failed_pvs}")

        return Result.Ok()

    def autosave_matches_checkpoint(self) -> Result:
        """
        Check if the saved checkpoint was loaded into autosave.
        :return: True if autosave's files match the checkpoint files. False otherwise.
        """
        if not self.save_manager.is_auto_load_checkpoint_enabled:
            return Result.Ok()

        missing_files = set()
        mismatched_files = set()

        currently_used_files = (
            self.save_manager.currently_used_machine.get_files_with_timestamp(self.name)
        )
        for currently_used_file in currently_used_files:
            checkpoint_file = self.save_manager.get_save_checkpoint_file_path(
                currently_used_file
            )
            if not checkpoint_file.exists():
                missing_files.add(checkpoint_file)
                continue

            if not filecmp.cmp(checkpoint_file, currently_used_file, shallow=False):
                mismatched_files.add(checkpoint_file)

        if missing_files:
            return Result.Fail(
                f"Missing files for {self.name}: {missing_files}. "
                f"Mismatched files: {mismatched_files}"
            )

        if mismatched_files:
            return Result.Fail(f"Mismatched files for {self.name}: {mismatched_files}")

        return Result.Ok()


class MotionComponentStateHandler(DockerComponentStateHandler):
    """
    Class for managing the state of a motion component. Generally checks whether some
    attributes of the motion component are properly functioning / set-up correctly.
    """

    def __init__(self, component: DockerComponent) -> None:
        super().__init__(component)

        states = [AnodesExistState(self)]
        self.states.update({state.name: state for state in states})

    def check_anode_pvs_exist(self) -> Result:
        """
        Check if the anodes environment variables that point to certain PVs exist.
        Some motion components silently fail parts of their setup if these PVs don't
        exist.
        :return: True if the anodes PV exists. False otherwise.
        """
        anodes_environment_variables = ["ANODE_X", "ANODE_Z"]
        non_existent_pvs = []

        for environment_variable in anodes_environment_variables:
            if environment_variable not in self.component.environment_variables:
                continue

            value = self.component.environment_variables[environment_variable]

            result = caget(value)
            if result is None:
                non_existent_pvs.append(value)

        if non_existent_pvs:
            message = f"Failed to read anode PVs for {self.name}: {non_existent_pvs}"
            return Result.Fail(message)

        return Result.Ok()
