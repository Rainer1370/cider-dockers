#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    ./scripts/select_settings.sh mx-4127
    source settings/environment.sh
    ./operate_machine.sh -m $MACHINE up -d
}

teardown_file() {
    ./operate_machine.sh -m $MACHINE down
}

@test "machine type is correct" {
    assert_equal $MACHINE eclipse
}

@test "machine is running the correct number of containers" {
    run bash -c "docker ps | grep -c sigray"
    assert_output 7
}

@test "machine is running the correct containers" {
    run bash -c "docker ps | grep sigray"

    # so these are the service names
    assert_output --partial "andor:$TAG-gen2"
    assert_output --partial "archiver:$TAG"
    assert_output --partial "excillum:$TAG"
    assert_output --partial "manta:$TAG-align"
    assert_output --partial "medm:$TAG"
    assert_output --partial "pxm1:$TAG-gen2"
    assert_output --partial "shadobox:$TAG"
}

@test "machine uses the correct shadobox defect files" {
    test_machine_is_using_the_correct_shadobox_defect_files 2315837375
}

@test "detectors start after motion" {
    test_container_started_after_motion andor pxm1
    test_container_started_after_motion shadobox pxm1
}

@test "machine has no duplicate EPICS_CA_SERVER_PORT" {
    test_machine_has_no_duplicate_ports $MACHINE
}

@test "utah detectors have the correct camera properties" {
    test_detectors_have_the_correct_camera_properties
}

@test "machine uses the correct pxm1 startup script" {
    run docker exec pxm1 cat ls st.cmd

    # TODO: Add test to check it uses 2 galils

    # Uses the PI rotation stage
    assert_line "< SPiiPlus.cmd"

    # Uses 3 USB meers
    assert_output -p meer0
    assert_output -p meer1
    assert_output -p meer2
    assert_line "< meer_usb.iocsh"
}