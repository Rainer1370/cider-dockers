import os

import pytest

from cider.core.config_io import ConfigIO
from cider.core.constants import PathConstants
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.epics_ioc import EpicsIoc
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector

os.environ["PYTHONASYNCIODEBUG"] = "1"


class TestSigraySource:
    docker_manager: OperateMachine | None = None
    compose_manager: DockerComposeFileManager | None = None
    simulated_shadobox: EpicsIoc | None = None

    @pytest.fixture(autouse=True)
    def setup_method(cls, constants: PathConstants):
        config_io = ConfigIO(constants)

        script_runner = ScriptAdapter(config_io)
        cls.docker_manager = OperateMachine(script_runner)
        machine_selector = MachineSelector(cls.docker_manager)
        machine_creator = MachineCreator(machine_selector)
        cls.compose_manager = DockerComposeFileManager(
            machine_creator
        )

        # TODO: CTS-332 Get port from base settings in config_managers when base settings are loaded in
        motion_telnet_port = 51010
        cls.pxm1 = EpicsIoc("pxm1:", motion_telnet_port)

    @pytest.mark.asyncio
    @pytest.mark.dependency(name="simulated_shadobox_started")
    async def test_simulated_detector_ioc_started(self) -> None:
        assert self.docker_manager.get_status("pxm1") == "running"
        assert await self.pxm1.check_connection()

    @pytest.mark.asyncio
    async def test_srps_sequencer_connects_the_srps_pv_to_the_gamma_pv(self) -> None:
        all_pvs = await self.pxm1.get_all_pvs()
        srps_pv = "pxm1:srps:Voltage_RBV"
        gamma_pv = "pxm1:GPS1:HV:voltage_RBV"

        srps_sequencer_variable = "Voltage_RBV"
        gamma_sequencer_variable = "GHighVoltage_RBV"

        inputs = [
            (srps_pv, srps_sequencer_variable),
            (gamma_pv, gamma_sequencer_variable),
        ]
        get_sequencer_variables_command = "seqChanShow srps"
        skip_pager_command = "100"

        for pv, variable in inputs:
            # Make sure srps and gamma PVs exist
            assert pv in all_pvs

            # Check the assigned variable names are connected
            result = await self.pxm1.send(
                f"{get_sequencer_variables_command} {variable}"
            )
            assert pv in result
            assert "Connected" in result
            assert "Monitored" in result

            # Skip the pager, so we can run the next command
            await self.pxm1.send(skip_pager_command)
