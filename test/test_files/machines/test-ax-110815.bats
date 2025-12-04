#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    ./scripts/select_settings.sh ax-110815
    source settings/environment.sh
    ./operate_machine.sh -m $MACHINE up -d
}

teardown_file() {
    ./operate_machine.sh -m $MACHINE down
}

get_container_start_time() {
    container_name=$1
    # Get the time the container started in seconds
    echo $(docker inspect --format='{{.State.StartedAt}}' $container_name | xargs -n1 date +%s -d)
}

test_container_started_after_apx1() {
    container_name=$1
    apx1_creation_time=$(get_container_start_time apx1)
    container_creation_time=$(get_container_start_time $container_name)

    # This returns 1 if true and 0 if false
    did_apx1_start_first=$(($apx1_creation_time < $container_creation_time))

    assert_equal $did_apx1_start_first 1
}

@test "machine is running the correct number of containers" {
    run bash -c "docker ps | grep -c sigray"
    assert_output 6
}

@test "machine is running the correct containers" {
    run bash -c "docker ps | grep sigray"

    # so these are the service names
    assert_output --partial "archiver:$TAG"
    assert_output --partial "apx1:$TAG"
    assert_output --partial "manta:$TAG-align"
    assert_output --partial "manta:$TAG-safety"
    assert_output --partial "medm:$TAG"
    assert_output --partial "shadobox:$TAG"
}

@test "machine uses the correct shadobox defect files" {
    test_machine_is_using_the_correct_shadobox_defect_files 2238867635
}

@test "shadobox started after apx1" {
    test_container_started_after_apx1 shadobox
}

@test "machine has no duplicate EPICS_CA_SERVER_PORT" {
    test_machine_has_no_duplicate_ports $MACHINE
}

@test "apex-1520 detectors have the correct camera properties" {
    test_detectors_have_the_correct_camera_properties
}

@test "apex-1520 mounts apex medm variation folder" {
    test_machine_mounts_the_correct_medm_variation_folder apex
}

@test "apex-1520 medm window opens" {
    test_window_is_open medm medm
}

@test "machine motion docker uses the correct runtime settings" {
    run ./operate_machine.sh config apx1 | grep st.cmd
    assert_output -p ax-110815/st.cmd
}