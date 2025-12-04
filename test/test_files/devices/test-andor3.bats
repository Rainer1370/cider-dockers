#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export SENSOR_SIZE_X=2048
    export SENSOR_SIZE_Y=2048
    export NUM_COLOR_CHANNELS=3
    export CONTAINER_NAME=andor-cmos
    export IOC_FOLDER=/opt/epics/synApps/support/areaDetector-master/ADAndor3
    export EPICS_CA_SERVER_PORT=$ANDOR_PORT

    start_devices andor $CONTAINER_NAME gen2
}

teardown_file() {
    stop_devices andor
}

@test "IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "andor3 can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray $CONTAINER_NAME
}

@test "andor3 runs as user sigray" {
    test_user_is_sigray $CONTAINER_NAME
}

@test "autosave folder is owned by user sigray" {
    test_container_autosave_folder_is_owned_by_user_sigray $CONTAINER_NAME
}

@test "andor3 logs its screen session" {
    test_ioc_logs_screen_session_into_folder $CONTAINER_NAME $IOC_FOLDER/iocs/andor3IOC/iocBoot/iocAndor3
}

@test "synApps module folders are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray $CONTAINER_NAME $IOC_FOLDER
}

@test "container has the correct EPICS_CA_SERVER_PORT" {
    EPICS_CA_SERVER_PORT=$(grep ANDOR_PORT settings/Docker_env.list | awk -F= '{print $2}')
    test_container_has_the_correct_port $CONTAINER_NAME $EPICS_CA_SERVER_PORT
}

@test "Image sizes are set correctly in st.cmd" {
    TOTAL_SENSOR_AREA=$(($SENSOR_SIZE_X * $SENSOR_SIZE_Y * NUM_COLOR_CHANNELS))

    run bash -c "docker exec $CONTAINER_NAME cat st.cmd | grep XSIZE"
    assert_output -p $SENSOR_SIZE_X

    run bash -c "docker exec $CONTAINER_NAME cat st.cmd | grep YSIZE"
    assert_output -p $SENSOR_SIZE_Y

    run bash -c "docker exec $CONTAINER_NAME cat st.cmd | grep NELEMENTS"
    assert_output -p $TOTAL_SENSOR_AREA
}
