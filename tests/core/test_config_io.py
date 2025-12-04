import pytest

from cider.core.config_io import ConfigIO

test_machine = "mx-4127"


@pytest.fixture(autouse=True)
def config(constants) -> ConfigIO:
    return ConfigIO(constants)


def test_get_existing_machines_retrieves_machines():
    config = ConfigIO()
    machines = config.get_existing_machines()
    assert test_machine in machines

    # Using the existing number of machines as of 3/21/2024 as a regression test
    assert len(machines) > 26


def test_load_common_settings_reads_the_correct_values(config):
    settings = config.load_common_settings()
    assert settings["EPICS_BASE"] == "/opt/epics/base"


def test_load_common_settings_does_not_evaluate_macros_or_commands(config):
    settings = config.load_common_settings()
    assert settings["MEDM_VARIATION"] == "$MACHINE"
    assert settings["TAG"] == "$(git --git-dir $REPO_ROOT/.git describe --tags)"


def test_get_config_filepath_returns_the_correct_path(constants, config):
    path = config.get_config_filepath(test_machine)
    assert path == constants.get_config_file_path(test_machine)


def test_load_config_reads_the_correct_values(config):
    settings = config.load_config(test_machine)
    assert settings["MACHINE"] == "mx-4127"


def test_load_config_returns_nothing_if_the_file_does_not_exist(config):
    nonexistent_machine = "bad"
    path = config.get_config_filepath(nonexistent_machine)
    assert not path.is_file()

    settings = config.load_config(nonexistent_machine)
    assert settings == {}


def test_create_config_creates_a_file_with_specific_settings(config):
    duplicate_machine = "duplicate_machine"

    # Copy the settings from another machine
    expected_settings = config.load_config(test_machine)
    config.create_config(duplicate_machine, expected_settings)

    # Check that the file was created
    copy_filepath = config.get_config_filepath(duplicate_machine)
    assert copy_filepath.is_file()

    # Make sure the created file is identical to the copied machine's file
    settings = config.load_config(duplicate_machine)
    assert settings == expected_settings


def test_create_config_rewrites_the_whole_file_if_it_exists(config):
    expected_settings = config.load_config(test_machine)

    # Create a test config file with extra variables that should be overwritten
    extra_setting = "EXTRA"
    settings_with_extra = expected_settings.copy()
    assert extra_setting not in settings_with_extra
    settings_with_extra[extra_setting] = extra_setting

    overwritten_machine = "overwritten_machine"
    config.create_config(overwritten_machine, settings_with_extra)

    # Overwrite the copy machine, erasing any extra variables
    config.create_config(overwritten_machine, expected_settings)
    actual_settings = config.load_config(overwritten_machine)
    assert extra_setting not in actual_settings
