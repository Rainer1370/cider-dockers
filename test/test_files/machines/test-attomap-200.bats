#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    ./scripts/select_settings.sh am-1133
    source settings/environment.sh
    ./operate_machine.sh -m $MACHINE up -d
}

teardown_file() {
    ./operate_machine.sh -m $MACHINE down
}

@test "machine type is correct" {
    assert_equal $MACHINE attomap-200
}

@test "machine is running the correct number of containers" {
    run bash -c "docker ps | grep -c sigray"
    assert_output 5
}

@test "machine is running the correct containers" {
    run bash -c "docker ps | grep sigray"

    # so these are the service names
    assert_output --partial "archiver:$TAG"
    assert_output --partial "labjack:$TAG"
    assert_output --partial "medm:$TAG"
    assert_output --partial "qd:$TAG"
    assert_output --partial "xrf1:$TAG"
}

@test "machine has no duplicate EPICS_CA_SERVER_PORT" {
    test_machine_has_no_duplicate_ports $MACHINE
}

@test "machine contains qd-calibrate" {
    run ./operate_machine.sh -p tools config --services
    assert_output -p "qd-calibrate"
}

@test "qd-calibrate does not start with the other containers" {
    run bash -c "docker ps | grep sigray"
    refute_output -p "qd-calibrate"
}