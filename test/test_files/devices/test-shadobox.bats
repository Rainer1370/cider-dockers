#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export IOC_PREFIX=TELE1
    export IOC_FOLDER=/opt/epics/synApps/support/areaDetector-master/ADTeledyne
    export IOC_WORKDIR=$IOC_FOLDER/iocs/teledyneIOC/iocBoot/iocTeledyne
    export EPICS_CA_SERVER_PORT=$(grep SHADOBOX_PORT $BASE_ENV_FILE | awk -F= '{print $2}')

    start_devices shadobox all
}

teardown_file() {
    stop_devices shadobox
}

compare_images() {
    # Build the original manch image
    cd $context
    ./build_shadobox.sh

    # Build our image
    cd ..
    docker-compose build $service_name

    # Rename the original manch image since both originals both use the epics:shadobox tag
    docker image tag epics:shadobox epics:$image_tag

    # Compare the differences
    container-diff diff --type=size daemon://epics:$image_tag daemon://compose:$image_tag >&3

    # TODO: Add assert that SIZE1 and SIZE2 are the same
}

# TODO: Test IOC running separately for each variation? (not in parallel since they all use the same port)
check_build_args() {
    teledyne_branch=$1
    # Check IOC is running
    # test_ioc_is_running $EPICS_CA_SERVER_PORT

    # Check IOC is using the right branch
    run bash -c "docker exec shadobox git branch"
    assert_output --partial "$teledyne_branch"
}

test_shadobox_ioc_can_write_to_autosave_as_user_sigray() {
    CONTAINER=$1

    # IOC searches for a camera before it does the autosave stuff
    sleep 240
    test_container_can_write_to_autosave_folder_as_user_sigray $CONTAINER
}

# bats file_tags=common
@test "variations do not share common files" {
    test_all_variation_folders_do_not_share_common_files shadobox
}

@test "variation folders contains the same files as their submodule" {
    skip "We're phasing out the old dockers, so we don't need to check this anymore"
    test_variation_folder_contains_the_same_files_as_its_submodule shadobox gen1 shadobox_prisma_gen1_docker
    test_variation_folder_contains_the_same_files_as_its_submodule shadobox gen2 shadobox_pxrm_gen2
    test_variation_folder_contains_the_same_files_as_its_submodule shadobox manch shadobox_prisma_manch_docker
    test_variation_folder_contains_the_same_files_as_its_submodule shadobox apex shadoboxapex150docker

    # file names are spelled differently, so diff doesn't trigger. We manually compared them
    # test_variation_folder_contains_the_same_files_as_its_submodule shadobox apex ax-1519
}

# bats file_tags=gen1
@test "check shadobox build args" {
    teledyne_branch=master
    check_build_args $teledyne_branch
}

@test "shadobox can write to autosave folder as user sigray" {
    test_shadobox_ioc_can_write_to_autosave_as_user_sigray shadobox
}

@test "shadobox logs its screen session" {
    test_ioc_logs_screen_session_into_folder shadobox $IOC_WORKDIR
}

@test "shadobox synApp module folders are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray shadobox $IOC_FOLDER
}

@test "shadobox has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port shadobox $EPICS_CA_SERVER_PORT
}

@test "shadobox loaded in camera_properties.db" {
    # Check that geo_mag PV was created
    run docker exec shadobox cat all_pvs.txt
    assert_output -p "geo_mag"
}