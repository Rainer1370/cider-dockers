#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export EPICS_CA_SERVER_PORT=$(grep MANTA_ALIGN_PORT settings/Docker_env.list | awk -F= '{print $2}')

    start_devices manta all
}

teardown_file() {
    stop_devices manta
}

test_build_args() {
    CONTAINER=$1
    CAMERA_ID=$2
    NELEMENTS=$3
    PREFIX=$4

    run docker exec $CONTAINER cat st.cmd
    assert_output -p $CAMERA_ID
    assert_output -p $NELEMENTS

    run docker exec $CONTAINER cat st.cmd.base
    assert_output -p $PREFIX
}

# bats file_tags=align

@test "manta align IOC is running" {
    skip "manta crashes after 15 seconds if manta is not connected and autosave doesn't exist"
    sleep 15
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

# TODO: Don't skip when we fix manta crashing (and remove its subtests)
@test "manta align can write to autosave folder as user sigray" {
    skip "IOC crashes if device is not connected, so autosave is never written to"
    test_container_can_write_to_autosave_folder_as_user_sigray manta-align
}

@test "manta align build arguments match the compose file" {
    test_build_args manta-align 10.0.2.105 8947712 MANTA1
}

@test "manta align runs as user sigray" {
    test_user_is_sigray manta-align
}

@test "manta align autosave folder is owned by user sigray" {
    test_container_autosave_folder_is_owned_by_user_sigray manta-align
}

@test "manta align logs its screen session" {
    skip "IOC crashes if device is not connected, so autosave is never written to"
    test_ioc_logs_screen_session_into_folder manta-align /opt/epics/synApps/support/areaDetector-master/ADVimba/iocs/vimbaIOC/iocBoot/iocVimba
}

@test "manta align synApps module folders and XML files are owned by user sigray" {
    IMAGE_FOLDER=/opt/epics/MantaImages
    VIMBA_FOLDER=/opt/epics/synApps/support/areaDetector-master/ADVimba
    GENICAM_FOLDER=/opt/epics/synApps/support/areaDetector-master/ADGenICam

    test_folder_in_container_is_owned_by_user_sigray manta-align $IMAGE_FOLDER
    test_folder_in_container_is_owned_by_user_sigray manta-align $VIMBA_FOLDER
    test_folder_in_container_is_owned_by_user_sigray manta-align $GENICAM_FOLDER
}

@test "manta align container has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port manta-align $EPICS_CA_SERVER_PORT
}

@test "manta align variation folders contains the same files as their submodule" {
    test_variation_folder_contains_the_same_files_as_its_submodule manta common mantadocker
}

# manta-safety
# bats file_tags=safety

@test "manta safety IOC is running" {
    skip "manta crashes after 15 seconds if manta is not connected and autosave doesn't exist"
    sleep 15
    EPICS_CA_SERVER_PORT=$MANTA_SAFETY_PORT
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

# TODO: Don't skip when we fix manta crashing (and remove its subtests)
@test "manta safety can write to autosave folder as user sigray" {
    skip "IOC crashes if device is not connected, so autosave is never written to"
    test_container_can_write_to_autosave_folder_as_user_sigray manta-safety
}

@test "manta safety build arguments match the compose file" {
    test_build_args manta-safety 10.0.2.100 26843136 MANTA2
}

@test "manta safety runs as user sigray" {
    test_user_is_sigray manta-safety
}

@test "manta safety autosave folder is owned by user sigray" {
    test_container_autosave_folder_is_owned_by_user_sigray manta-safety
}

@test "manta safety logs its screen session" {
    skip "IOC crashes if device is not connected, so autosave is never written to"
    test_ioc_logs_screen_session_into_folder manta-safety /opt/epics/synApps/support/areaDetector-master/ADVimba/iocs/vimbaIOC/iocBoot/iocVimba
}

@test "manta safety synApps module folders and XML files are owned by user sigray" {
    IMAGE_FOLDER=/opt/epics/MantaImages
    VIMBA_FOLDER=/opt/epics/synApps/support/areaDetector-master/ADVimba
    GENICAM_FOLDER=/opt/epics/synApps/support/areaDetector-master/ADGenICam

    test_folder_in_container_is_owned_by_user_sigray manta-safety $IMAGE_FOLDER
    test_folder_in_container_is_owned_by_user_sigray manta-safety $VIMBA_FOLDER
    test_folder_in_container_is_owned_by_user_sigray manta-safety $GENICAM_FOLDER
}

@test "manta safety container has the correct EPICS_CA_SERVER_PORT" {
    EPICS_CA_SERVER_PORT=$(grep MANTA_SAFETY_PORT settings/Docker_env.list | awk -F= '{print $2}')
    test_container_has_the_correct_port manta-safety $EPICS_CA_SERVER_PORT
}

@test "manta safety variation folders contains the same files as their submodule" {
    test_variation_folder_contains_the_same_files_as_its_submodule manta common mantasafetydocker
}