#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export IOC_PREFIX=XSPRESS3-EXAMPLE
    export IOC_FOLDER=/opt/epics/synApps/support/areaDetector-R3-7/xspress3
    export IOC_WORKDIR=$IOC_FOLDER/iocs/xspress3IOC/iocBoot/iocDualMini_4Channel
    export EPICS_CA_SERVER_PORT=$(grep QD_PORT $BASE_ENV_FILE | awk -F= '{print $2}')

    start_devices qd all
}

teardown_file() {
    stop_devices qd
}

# @test "variations do not share common files" {
#     test_variation_folders_do_not_share_common_files qd common
# }

@test "qd IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "qd can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray qd
}

@test "qd logs its screen session" {
    test_ioc_logs_screen_session_into_folder qd $IOC_WORKDIR
}

@test "qd synApp module folders files are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray qd $IOC_FOLDER
}

@test "qd has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port qd $EPICS_CA_SERVER_PORT
}