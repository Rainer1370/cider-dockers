import time
from collections import defaultdict
from pathlib import Path

from cider.core.config_io import ConfigIO
from cider.core.constants import ComponentType
from cider.core.docker_component_state import AutosaveMatchesSnapshotState
from cider.core.docker_component_state_handler import (
    DockerComponentStateHandler,
    MotionComponentStateHandler,
)
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.medm_io import MedmPrototypes
from cider.core.operate_machine import OperateMachine
from cider.core.save_load_manager import AutoSaveContent
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector


class TestCurrentMachine:
    def setup(self) -> None:
        config_io = ConfigIO()
        script_adapter = ScriptAdapter(config_io)
        operate_machine = OperateMachine(script_adapter)
        machine_selector = MachineSelector(operate_machine)
        machine_creator = MachineCreator(machine_selector)
        self.compose_manager = DockerComposeFileManager(machine_creator)

        self.states: list[DockerComponentStateHandler] = []
        components = self.compose_manager.current_components
        for component in components:
            if "base" in component.name:
                continue

            component_type = self.get_component_type(component.standard_service_name)
            if component_type in MedmPrototypes.MOTION_COMPONENTS:
                states = MotionComponentStateHandler(component)
            else:
                states = DockerComponentStateHandler(component)

            self.states.append(states)

    @staticmethod
    def get_component_type(component_name: str) -> ComponentType | None:
        try:
            return ComponentType(component_name)
        except ValueError:
            # Some Components don't have a type (e.g., sigray-iocs)
            return None

    def test_component_statuses(self) -> None:
        unhealthy = defaultdict(list)
        for component in self.states:
            is_healthy = component.check_status()
            if is_healthy:
                continue

            for state in component.states.values():
                if not state.success:
                    unhealthy[component.name].append(state)

        assert unhealthy == {}

    def test_autosave_is_overwritten_by_checkpoint_on_docker_restart(self) -> None:
        assert self.states[0].save_manager.is_auto_load_checkpoint_enabled

        # Modify one of the detector acquire time PVs to force a failure (shouldn't affect normal operations)
        # TELE1: cam1:AcquireTime
        pv_to_change = ":cam1:AcquireTime"
        modified_handler, autosave_file = self._modify_autosave_pv(pv_to_change)

        assert modified_handler is not None
        assert modified_handler.check_status() == False

        checkpoint_file = modified_handler.save_manager.get_save_checkpoint_file_path(
            autosave_file
        )
        assert checkpoint_file.exists()

        # Restarting the docker should restore the saved values
        modified_handler.component.recreate_docker_container()

        state = AutosaveMatchesSnapshotState(modified_handler)
        state.update()

        timeout_secs = 10
        start_time = time.time()
        while time.time() - start_time < timeout_secs and not state.success:
            state.update()

        if state.success:
            assert True
            return

        assert (
            False
        ), f"{modified_handler.component.name} failed to restore checkpoint with state {state.result}"

    def _modify_autosave_pv(
        self, pv_substring: str
    ) -> tuple[DockerComponentStateHandler | None, Path | None]:
        """
        Modifies one of the autosave PVs to force a failure in the AutosavePVState check.
        This will only modify the first file it finds with the desired pv substring.
        :param pv_substring: A substring of the PV we want to modify (e.g. ":cam1:AcquireTime").
        :return: The state handler of the component that was modified, or None if none were modified.
        """
        modified_handler = None
        file = None

        for handler in self.states:
            if modified_handler:
                break

            outputs: list[
                AutoSaveContent
            ] = handler.save_manager.changed_component_output.get(
                handler.component.name, []
            )
            for autosave_content in outputs:
                if modified_handler:
                    break

                assert (
                    handler.save_manager.source_dir
                    == handler.save_manager.CURRENTLY_USED_SETTINGS
                )
                text = autosave_content.previous_content
                if pv_substring not in text:
                    continue

                for line in text.splitlines():
                    if pv_substring not in line:
                        continue

                    # We must be able to set the PV
                    (
                        pv,
                        value,
                    ) = handler.save_manager._extract_pv_and_value_from_autosave_line(
                        line
                    )
                    if not (pv and value):
                        continue

                    # Prevent autosave from overwriting our changes
                    handler.component.stop_docker_container()

                    handler.save_manager.set_autosave_pv(
                        ComponentType(handler.component.name),
                        autosave_content.file_name,
                        pv,
                        float(value) + 1.0,
                    )
                    modified_handler = handler
                    file = autosave_content.source_file_path
                    break

        return modified_handler, file
