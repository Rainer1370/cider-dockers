#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    ./scripts/select_settings.sh mx-4123
    source settings/environment.sh
    ./operate_machine.sh -m $MACHINE up -d
}

teardown_file() {
    ./operate_machine.sh -m $MACHINE down
}

@test "machine type is correct" {
    assert_equal $MACHINE gen2
}

@test "machine is running the correct number of containers" {
    run bash -c "docker ps | grep -c sigray"
    assert_output 7
}

@test "machine is running the correct containers" {
    run bash -c "docker ps | grep sigray"
    assert_output --partial "archiver"
    assert_output --partial "andor:$TAG-gen2"
    assert_output --partial "manta:$TAG-align"
    assert_output --partial "medm:$TAG"
    assert_output --partial "meer"
    assert_output --partial "pxm1:$TAG-gen2"
    assert_output --partial "shadobox:$TAG"
}

@test "machine uses the correct shadobox defect files" {
    test_machine_is_using_the_correct_shadobox_defect_files 2133881676
}

@test "machine has no duplicate EPICS_CA_SERVER_PORT" {
    test_machine_has_no_duplicate_ports $MACHINE
}

@test "gen2 detectors have the correct camera properties" {
    test_detectors_have_the_correct_camera_properties
}

@test "gen2 mounts the correct medm variation folder" {
    test_machine_mounts_the_correct_medm_variation_folder gen2
}

@test "gen2 medm window opens" {
    test_window_is_open medm medm
}