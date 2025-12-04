#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load

setup_file() {
    cd shadobox
}

teardown() {
    # Only run teardown if the test was not skipped
    if [[ ! "$BATS_TEST_SKIPPED" ]]; then
        docker stop shadobox
        docker rm shadobox
    fi
}

test_start_container() {
    context=$1
    cd $context

    # Need to extract the build command and pass in cam_sn since we have Docker_env.list in the wrong place
    export SN=2022823258
    BUILD_COMMAND='cat build_shadobox.sh | grep -A20 "docker build" | bash'
    eval $BUILD_COMMAND

    # Ignore everything before the run command
    RUN_COMMAND="cat run_shadobox.sh | grep 'docker run' -A10"

    # Modify the path to Docker_env.list from ../settings/Docker_env.list to ../../settings/Docker_env.list
    RUN_COMMAND="$RUN_COMMAND | sed -e 's/\(^.*env-file\) ../\1 ..\/..\/..\/settings/g' | bash"

    # Check that the container
    run bash -c "eval $RUN_COMMAND"
    assert_success
    run bash -c "docker ps | grep shadobox"
    refute_output ""
}

@test "original gen1 shadobox container builds and runs" {
    test_start_container shadobox_prisma_gen1_docker
}

@test "original gen2 shadobox container builds and runs" {
    skip "Can't build because of spdlog library"
    test_start_container shadobox_pxrm_gen2
}

@test "original manch shadobox container builds and runs" {
    test_start_container shadobox_prisma_manch_docker
}