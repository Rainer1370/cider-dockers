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


class TestSimulatedShadobox:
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

        cls.compose_manager.select_machine("mx-4127")
        cls.compose_manager.config_manager.settings["START_SIMDET"] = "true"
        cls.compose_manager.config_manager.save_config()
        cls.docker_manager.script_adapter.update_environment()
        cls.docker_manager.start("shadobox")

        # TODO: CTS-332 Get port from base settings in config_managers when base settings are loaded in
        simulated_shadobox_telnet_port = 51200
        cls.simulated_shadobox = EpicsIoc("13SIM1:", simulated_shadobox_telnet_port)

    @pytest.mark.asyncio
    @pytest.mark.dependency(name="simulated_shadobox_started")
    async def test_simulated_detector_ioc_started(self) -> None:
        assert self.docker_manager.get_status("shadobox") == "running"
        assert await self.simulated_shadobox.check_connection()

    @pytest.mark.asyncio
    @pytest.mark.dependency(depends=["simulated_shadobox_started"])
    async def test_simulated_detector_loaded_teledyne_template_db(self) -> None:
        """
        Checking the last PV in the teledyne.template file, because if the IOC fails to load the
        db file part way through, it will load anything after the failed PV
        """
        last_pv_in_teledyne_template_db = "cam1:TeleDPCActive_RBV"
        value = await self.simulated_shadobox.get_pv(last_pv_in_teledyne_template_db)
        assert "not found" not in value
