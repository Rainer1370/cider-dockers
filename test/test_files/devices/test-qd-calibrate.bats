#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export COMPONENT=qd-calibrate
    export LOG_FOLDER_PARENT=/opt/xspress3-autocalib-master
    export EPICS_CA_SERVER_PORT=$QD_CALIBRATE_PORT
    # start_devices qd_calibrate $COMPONENT
}

teardown_file() {
    stop_devices $COMPONENT
}

@test "screen session is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "port is open" {
    run bash -c "netstat -nlp | grep $QD_CALIBRATE_PORT"
    refute_output ""
}

@test "website is running" {
    # The website takes some time to come up
    sleep 1
    
    run curl http://localhost:$QD_CALIBRATE_PORT
    assert_output -p "Quantum Detectors"
}

@test "container logs its screen session" {
    test_ioc_logs_screen_session_into_folder $COMPONENT $LOG_FOLDER_PARENT
}