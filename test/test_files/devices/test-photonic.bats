#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export SENSOR_SIZE_X=4096
    export SENSOR_SIZE_Y=4096
    export NUM_COLOR_CHANNELS=3

    start_devices aravis photonic
}

teardown_file() {
    stop_devices photonic
}

@test "IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "photonic can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray photonic
}

@test "photonic runs as user sigray" {
    test_user_is_sigray photonic
}

@test "autosave folder is owned by user sigray" {
    test_container_autosave_folder_is_owned_by_user_sigray photonic
}

@test "photonic logs its screen session" {
    test_ioc_logs_screen_session_into_folder photonic /opt/epics/synApps/support/areaDetector-master/ADAravis/iocs/aravisIOC/iocBoot/iocAravis
}

@test "synApps module folders are owned by user sigray" {
    IOC_FOLDER=/opt/epics/synApps/support/areaDetector-master/ADAravis
    GENICAM_FOLDER=/opt/epics/synApps/support/areaDetector-master/ADGenICam

    test_folder_in_container_is_owned_by_user_sigray photonic $IOC_FOLDER
    test_folder_in_container_is_owned_by_user_sigray photonic $GENICAM_FOLDER
}

@test "container has the correct EPICS_CA_SERVER_PORT" {
    EPICS_CA_SERVER_PORT=$(grep photonic_PORT settings/Docker_env.list | awk -F= '{print $2}')
    test_container_has_the_correct_port photonic $EPICS_CA_SERVER_PORT
}

@test "Container has the environment variables required to run st.cmd" {
    config=$(./operate_device.sh photonic photonic config)

    DETECTOR_IP=$(echo "$config" | grep DETECTOR_IP | awk -F": " '{print $2}')
    DETECTOR_NAME=$(echo "$config" | grep DETECTOR_NAME | awk -F": " '{print $2}')
    DETECTOR_PORT_DRIVER=$(echo "$config" | grep DETECTOR_PORT_DRIVER | awk -F": " '{print $2}')

    run docker exec photonic env

    assert_output -p "DETECTOR_IP=$DETECTOR_IP"
    assert_output -p "DETECTOR_NAME=$DETECTOR_NAME"
    assert_output -p "DETECTOR_PORT_DRIVER=$DETECTOR_PORT_DRIVER"
}

# bats test_tags=dog
@test "Image sizes are set correctly in st.cmd" {
    TOTAL_SENSOR_AREA=$(($SENSOR_SIZE_X * $SENSOR_SIZE_Y * NUM_COLOR_CHANNELS))

    run bash -c "docker exec photonic cat st.cmd | grep XSIZE"
    assert_output -p $SENSOR_SIZE_X

    run bash -c "docker exec photonic cat st.cmd | grep YSIZE"
    assert_output -p $SENSOR_SIZE_Y

    run bash -c "docker exec photonic cat st.cmd | grep NELEMENTS"
    assert_output -p $TOTAL_SENSOR_AREA
}
