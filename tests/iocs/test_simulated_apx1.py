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


class TestSimulatedApx1:
    docker_manager: OperateMachine | None = None
    compose_manager: DockerComposeFileManager | None = None
    simulated_apx1: EpicsIoc | None = None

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

        cls.compose_manager.select_machine("ax-1523")
        cls.compose_manager.config_manager.settings["START_SIMMOT"] = "true"
        cls.compose_manager.config_manager.save_config()
        cls.docker_manager.script_adapter.update_environment()
        cls.docker_manager.start("apx1")

        # TODO: CTS-332 Get port from base settings in config_managers when base settings are loaded in
        simulated_apx1_telnet_port = 8100
        cls.simulated_apx1 = EpicsIoc("apx1:", simulated_apx1_telnet_port)

    @pytest.mark.asyncio
    @pytest.mark.dependency(name="simulated_apx1_started")
    async def test_simulated_apx1_ioc_started(self) -> None:
        assert self.docker_manager.get_status("apx1") == "running"
        assert await self.simulated_apx1.check_connection()

    @pytest.mark.skip(
        reason="The motion IOCs (apx1, pxm1, xrf1) have a 'Got a sigPipe signal' error that seems to be blocking responses in inputs"
    )
    @pytest.mark.asyncio
    @pytest.mark.dependency(depends=["simulated_apx1_started"])
    async def test_simulated_apx1_loaded_spii_drive_db(self) -> None:
        """
        Checking the last PV in the SpiiDrive.db file, because if the IOC fails to load the
        db file part way through, it will load anything after the failed PV
        """
        last_pv_in_spii_drive_db = "apx1:spii:HomeLink"
        value = await self.simulated_apx1.get_pv(
            last_pv_in_spii_drive_db, without_prefix=True
        )
        assert "not found" not in value
