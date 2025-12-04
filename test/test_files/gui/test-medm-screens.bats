#!/usr/bin/env bats

load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

teardown() {
    stop_devices medm
}

# This isn't in setup because starting all containers messes up the medm display count
start_container_and_wait() {
    start_devices medm medm-$IMAGE_TAG

    # Wait until all screens are up
    sleep 4
}

test_correct_number_of_screens_are_open() {
    start_container_and_wait $IMAGE_TAG

    get_open_medm_screens="docker exec medm-$IMAGE_TAG wmctrl -lx | grep 'display.Medm'"
    get_number_of_medm_screens="wc -l"

    run bash -c "$get_open_medm_screens | $get_number_of_medm_screens"
    assert_output 7
}

@test "gen1 has correct number of screens" {
    IMAGE_TAG=gen1
    test_correct_number_of_screens_are_open IMAGE_TAG
}

@test "gen2 has correct number of screens" {
    IMAGE_TAG=gen2
    test_correct_number_of_screens_are_open IMAGE_TAG
}
