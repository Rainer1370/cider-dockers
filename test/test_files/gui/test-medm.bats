#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    start_devices medm all
}

teardown_file() {
    stop_devices medm
}

find_filter_wheel_in_prisma_adl() {
    run bash -c "docker exec medm-$IMAGE_TAG grep 'Filter Wheel' all_adl/Prisma.adl"
}

test_can_communicate_with_dage() {
    docker exec medm-$IMAGE_TAG apt install net-tools
    run bash -c "docker exec medm-$IMAGE_TAG netstat -tpla | grep 8110 | grep medm"
    refute_output ""
}

# bats file_tags=tools
@test "variations do not share common files" {
    variations=$(find components/medm -maxdepth 1 -type d | awk -F/ '{print $3}' | grep -v 'submodules' | tr '\n' ' ')
    echo "MEDM Variations: $variations"
    test_variation_folders_do_not_share_common_files medm $variations
}

@test "gen1 variation folders contains the same files as their submodule" {
    test_variation_folder_contains_the_same_files_as_its_submodule medm gen1 medm_docker_prisma_gen1
}

@test "gen2 variation folders contains the same files as their submodule" {
    test_variation_folder_contains_the_same_files_as_its_submodule medm gen2 medmdocker
}

@test "apex variation folders contains the same files as their submodule" {
    test_variation_folder_contains_the_same_files_as_its_submodule medm apex medm_apex150_docker
}

@test "ax-1519 variation folders contains the same files as their submodule" {
    test_variation_folder_contains_the_same_files_as_its_submodule medm apex-1519 ax-1519
}

# bats file_tags=medm
@test "medm mounts start_medm_screens" {
    test_start_medm_screens_is_mounted medm
}

@test "medm window opens" {
    test_window_is_open medm medm
}

@test "medm can communicate with dage" {
    skip "TODO: Move this to integration tests"
    IMAGE_TAG=""
    test_can_communicate_with_dage IMAGE_TAG
}

# bats file_tags=prisma
@test "prisma includes Filter Wheel in its Prisma.adl" {
    IMAGE_TAG=gen1
    find_filter_wheel_in_prisma_adl IMAGE_TAG
    refute_output ""
}

@test "prisma can communicate with dage" {
    skip "TODO: Move this to integration tests"
    IMAGE_TAG=prisma
    test_can_communicate_with_dage IMAGE_TAG
}

# bats file_tags=apex
@test "apex can communicate with dage" {
    skip "TODO: Move this to integration tests"
    IMAGE_TAG=apex
    test_can_communicate_with_dage IMAGE_TAG
}