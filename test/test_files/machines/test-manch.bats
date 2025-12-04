#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    ./operate_machine.sh -m manch up -d
}

teardown_file() {
    ./operate_machine.sh -m manch down
}

@test "machine is running the correct number of containers" {
    run bash -c "docker ps | grep -c sigray"
    assert_output "7"
}

@test "machine is running the correct containers" {
    run bash -c "docker ps | grep sigray"
    assert_output --partial "archiver"
    assert_output --partial "andor:$TAG-gen2"
    assert_output --partial "imagej"
    assert_output --partial "manta:$TAG-align"
    assert_output --partial "medm:$TAG"
    assert_output --partial "pxm1:$TAG-manch"
    assert_output --partial "shadobox:$TAG"
}

@test "machine is passed the correct andor cam_sn" {
    run bash -c "docker exec andor ls /opt/epics/synApps/support/areaDetector-master/ADAndor/andorSupport/defect_correction_data"
    assert_output --partial "21709"
}

@test "machine uses the correct shadobox defect files" {
    skip "No machine is using manch"
    test_machine_is_using_the_correct_shadobox_defect_files 2022823258
}

@test "machine has no duplicate EPICS_CA_SERVER_PORT" {
    test_machine_has_no_duplicate_ports manch
}