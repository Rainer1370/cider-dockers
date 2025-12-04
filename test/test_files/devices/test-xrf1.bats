#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export GALIL_IOC_FOLDER="/opt/epics/synApps/iocs"
    export GALIL_WORKDIR="$GALIL_IOC_FOLDER/xrf1/iocBoot/iocxrf1"
    export EPICS_CA_SERVER_PORT=$(grep PXM1_PORT $BASE_ENV_FILE | awk -F= '{print $2}')
    export COMPONENT=xrf1
    
    start_devices $COMPONENT all
}

teardown_file() {
    stop_devices $COMPONENT
}

test_container_uses_the_correct_ioc_repo() {
    IOC_REPO="$COMPONENT"

    run bash -c "docker exec $COMPONENT git remote -v"
    assert_output --partial "$IOC_REPO.git"
}

# @test "variation folders contains the same files as their submodule" {
#     test_variation_folder_contains_the_same_files_as_its_submodule $COMPONENT common xcl1docker
# }

@test "IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "container has the correct build arguments" {
    test_container_uses_the_correct_ioc_repo
}

@test "ioc can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray $COMPONENT
}

@test "ioc logs its screen session" {
    test_ioc_logs_screen_session_into_folder $COMPONENT $GALIL_WORKDIR
}

@test "synApp module folders are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray $COMPONENT $GALIL_IOC_FOLDER
}

@test "container has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port $COMPONENT $EPICS_CA_SERVER_PORT
}