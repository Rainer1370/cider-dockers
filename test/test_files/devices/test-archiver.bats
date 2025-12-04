#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    start_devices archiver all
}

teardown_file() {
    stop_devices archiver
}

@test "container is running" {
    run bash -c "docker ps | grep archiver"
    assert_success
    refute_output ""
}

@test "port is open" {
    run bash -c "netstat -nlp | grep 17665"
    refute_output ""
}

@test "website is running" {
    # The website takes some time to come up
    sleep 50

    run curl http://localhost:$ARCHIVER_PORT/mgmt/ui/index.html
    assert_output -p "appliance archiver"
}

@test "variation folders contains the same files as their submodule" {
    test_variation_folder_contains_the_same_files_as_its_submodule archiver common epicsarchiverdocker
}