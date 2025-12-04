#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export IOC_FOLDER="/opt/epics/synApps/iocs/LabJack/iocBoot/iocLabJack_T7"
    export EPICS_CA_SERVER_PORT=$(grep LABJACK_PORT $BASE_ENV_FILE | awk -F= '{print $2}')

    start_devices labjack all
}

teardown_file() {
    stop_devices labjack
}

@test "IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

# @test "container has the correct build arguments" {
#     test_container_uses_the_correct_ioc_repo
# }

@test "post IOC start command has been added to st.cmd" {
    run docker exec labjack cat st.cmd
    assert_output -p "< post.cfg"
}

@test "post IOC start file is in the container" {
    run docker exec labjack ls
    assert_output -p "post.cfg"
}

@test "ioc can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray labjack
}

@test "ioc logs its screen session" {
    test_ioc_logs_screen_session_into_folder labjack $IOC_FOLDER
}

@test "synApp module folders are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray labjack $IOC_FOLDER
}

@test "container has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port labjack $EPICS_CA_SERVER_PORT
}