import pytest

from cider.core.config_io import ConfigIO
from cider.core.constants import PathConstants
from cider.core.epics_ioc import EpicsIoc
from tests.iocs.utils import create_component_status


class TestMcdaq:
    @classmethod
    def setup_class(
        cls,
    ) -> None:
        constants = PathConstants()
        config_io = ConfigIO(constants)

        telnet_port_name = "MCDAQ_ETC_TL_PORT"
        telnet_port = config_io.load_common_settings().get(telnet_port_name)
        if telnet_port is None:
            raise ValueError(f"{telnet_port_name} not found in common settings")

        prefix = "ETC:"
        cls.ioc = EpicsIoc(prefix, int(telnet_port))

        cls.component = "mcdaq"
        cls.component_status = create_component_status(cls.component)

        # Save information for teardown
        cls.should_stop = False
        if cls.component_status.is_running():
            cls.should_stop = True

        cls.component_status.docker_manager.start(cls.component)

    @classmethod
    def teardown_class(cls) -> None:
        if cls.should_stop:
            cls.component_status.docker_manager.stop(cls.component)

    @pytest.mark.asyncio
    async def test_ioc_started(self) -> None:
        assert self.component_status.is_running()
        assert await self.ioc.check_connection()

    def test_autosave_was_created(self) -> None:
        assert self.component_status.autosave_was_created()

    def test_log_files_were_created(self) -> None:
        assert self.component_status.log_files_were_created()

    def test_device_can_be_pinged(self) -> None:
        assert self.component_status.is_connected()

    def test_autosave_pvs_are_correct(self) -> None:
        assert self.component_status.autosave_pvs_match_ioc()
