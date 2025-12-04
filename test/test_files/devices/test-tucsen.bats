#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export IOC_PREFIX=TUCSEN1
    export IOC_FOLDER=/opt/epics/synApps/support/areaDetector-R3-7/ADTucsen
    export IOC_WORKDIR=$IOC_FOLDER/iocs/tucsenIOC/iocBoot/iocTucsen
    export EPICS_CA_SERVER_PORT=$(grep TUCSEN1_PORT $BASE_ENV_FILE | awk -F= '{print $2}')
    export COMPONENT=tucsen

    start_devices $COMPONENT all
}

teardown_file() {
    stop_devices $COMPONENT
}

# @test "variations do not share common files" {
#     test_variation_folders_do_not_share_common_files qd common
# }

@test "tucsen IOC is running" {
    CONTAINER_NAME=tucsen
    IOC=tucsen
    test_ioc_is_running CONTAINER_NAME COMPONENT
}

@test "tucsen container can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray $COMPONENT
}

@test "tucsen IOC logs its screen session" {
    test_ioc_logs_screen_session_into_folder $COMPONENT $IOC_WORKDIR
}

@test "tucsen container synApp module folders files are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray $COMPONENT $IOC_FOLDER
}

@test "tucsen container has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port $COMPONENT $EPICS_CA_SERVER_PORT
}