#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    ./scripts/select_settings.sh ax-1519
    source settings/environment.sh
    ./operate_machine.sh -m $MACHINE up -d
}

teardown_file() {
    ./operate_machine.sh -m $MACHINE down
}

@test "machine type is correct" {
    assert_equal $MACHINE apex-1519
}

@test "machine is running the correct number of containers" {
    run bash -c "docker ps | grep -c sigray"
    assert_output 6
}

@test "machine is running the correct containers" {
    run bash -c "docker ps | grep sigray"

    # so these are the service names
    assert_output --partial "archiver:$TAG"
    assert_output --partial "manta:$TAG-align"
    assert_output --partial "manta:$TAG-safety"
    assert_output --partial "medm:$TAG"
    assert_output --partial "shadobox:$TAG"
    assert_output --partial "apx1:$TAG"
}

@test "machine uses the correct shadobox defect files" {
    test_machine_is_using_the_correct_shadobox_defect_files 2225896745
}

@test "detectors started after motion" {
    test_container_started_after_motion shadobox apx1
}

@test "machine has no duplicate EPICS_CA_SERVER_PORT" {
    test_machine_has_no_duplicate_ports $MACHINE
}

@test "apex-1519 detectors have the correct camera properties" {
    test_detectors_have_the_correct_camera_properties
}

@test "machine motion docker uses the correct runtime settings" {
    run ./operate_machine.sh config apx1 | grep st.cmd
    assert_output -p apex-1519/st.cmd
}