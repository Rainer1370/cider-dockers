#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export EPICS_CA_SERVER_PORT=$(grep MEER_PORT $BASE_ENV_FILE | awk -F= '{print $2}')
    start_devices meer all
}

teardown_file() {
    stop_devices meer
}

@test "IOC is running" {
    test_ioc_is_running $MEER_TL_PORT
}

@test "meer can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray meer
}

@test "meer logs its screen session" {
    test_ioc_logs_screen_session_into_folder meer /opt/epics/synApps/iocs/meer/iocBoot/iocmeer/
}

@test "synApps module folders are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray meer /opt/epics/synApps/iocs
}

@test "container has the correct EPICS_CA_SERVER_PORT" {
    EPICS_CA_SERVER_PORT=$(grep MEER_PORT $BASE_ENV_FILE | awk -F= '{print $2}')
    test_container_has_the_correct_port meer $EPICS_CA_SERVER_PORT
}