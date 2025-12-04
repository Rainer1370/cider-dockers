#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    COMPONENT=imagej
    start_devices $COMPONENT all

    # Install wmctrl for testing
    # TODO: Move this into Dockerfile when we get rid of the old repo
    docker exec $COMPONENT apt-get install wmctrl -y
}

teardown_file() {
    stop_devices $COMPONENT
}

@test "imagej window opens" {
    test_docker_screen_session_is_running $COMPONENT $COMPONENT
    test_window_is_open $COMPONENT ImageJ
}

@test "imagej logs its screen session to iocData" {
    test_ioc_logs_screen_session_into_folder $COMPONENT /opt/ImageJ
}

@test "variation folders contains the same files as their submodule" {
    test_variation_folder_contains_the_same_files_as_its_submodule $COMPONENT common imagejdocker
}