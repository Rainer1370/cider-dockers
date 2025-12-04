import pytest

from cider.core.config_io import ConfigIO
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector


@pytest.fixture
def creator(constants):
    config_io = ConfigIO(constants)
    script_runner = ScriptAdapter(config_io)
    docker_manager = OperateMachine(script_runner)
    machine_selector = MachineSelector(docker_manager)
    return MachineCreator(machine_selector)


def test_start_as_the_current_machine(creator):
    assert creator.serial_number == creator.config_io.get_current_machine()
    assert creator.settings == creator.config_io.load_config(creator.serial_number)


def test_create_config_fails_if_there_is_no_serial_number_or_settings(creator):
    creator.serial_number = ""
    creator.settings = {}
    assert creator.save_config() is False


def test_create_config_fails_if_there_is_no_serial_number(creator):
    creator.serial_number = ""
    creator.settings = {"test": "test"}
    assert creator.save_config() is False


def test_create_config_fails_if_there_are_no_settings(creator):
    creator.serial_number = "test"
    creator.settings = {}
    assert creator.save_config() is False


def test_combined_settings_overwrites_common_settings_with_machine_settings(creator):
    test_machine = "mx-4127"
    creator.load_machine_settings(test_machine)

    overwritten_setting = "FLIR1_IP"

    # It's in both machine and common settings
    assert overwritten_setting in creator.settings
    assert overwritten_setting in creator.common_settings

    # It has different values in machine and common
    assert (
        creator.settings[overwritten_setting]
        != creator.common_settings[overwritten_setting]
    )

    # Its value matches machine settings
    assert (
        creator.settings[overwritten_setting]
        == creator.combined_settings[overwritten_setting]
    )


def test_change_setting_name(creator):
    test_machine = "mx-4127"
    creator.load_machine_settings(test_machine)

    old_name = "MACHINE"
    new_name = "NEW_MACHINE"

    assert old_name in creator.settings
    assert new_name not in creator.settings

    creator.set_new_setting_name(new_name, old_name)

    assert old_name not in creator.settings
    assert new_name in creator.settings


def test_change_setting_value(creator):
    test_machine = "mx-4127"
    creator.load_machine_settings(test_machine)

    setting_name = "MACHINE"
    new_value = "NEW_VALUE"

    assert setting_name in creator.settings
    assert creator.settings[setting_name] != new_value

    creator.set_new_setting_value(setting_name, new_value)

    assert setting_name in creator.settings
    assert creator.settings[setting_name] == new_value


def test_changing_setting_to_default_removes_it(creator):
    test_machine = "mx-4127"
    creator.load_machine_settings(test_machine)

    setting_name = "HOSTSHORT"
    default_value = creator.common_settings[setting_name]

    assert setting_name in creator.settings
    assert creator.settings[setting_name] != default_value

    creator.set_new_setting_value(setting_name, default_value)

    assert setting_name not in creator.settings


def test_evaluate_variable(creator):
    test_machine = "mx-4127"
    creator.load_machine_settings(test_machine)

    assert creator.evaluate_current_machine_variable("$MACHINE") == "mx-4127"
