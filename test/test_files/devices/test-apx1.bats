#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export GALIL_IOC_FOLDER="/opt/epics/synApps/iocs"
    export GALIL_WORKDIR="$GALIL_IOC_FOLDER/apx1/iocBoot/iocapx1"
    export EPICS_CA_SERVER_PORT=$(grep PXM1_PORT $BASE_ENV_FILE | awk -F= '{print $2}')

    start_devices apx1 all
}

teardown_file() {
    stop_devices apx1
}

test_container_uses_the_correct_ioc_repo() {
    IOC_REPO="apx1"

    run bash -c "docker exec apx1 git remote -v"
    assert_output --partial "$IOC_REPO.git"
}

test_motorpigcs2_uses_the_correct_branch() {
    run bash -c "docker exec apx1-$IMAGE_TAG bash -c 'cd /opt/epics/synApps/support/motor-R7-1/modules/motorPIGCS2 && git branch'"
}

# bats file_tags=common
@test "variation folders contains the same files as their submodule" {
    test_variation_folder_contains_the_same_files_as_its_submodule apx1 common xcl1docker
}

# bats test_tags=dog
@test "variations do not share common files" {
    test_all_variation_folders_do_not_share_common_files shadobox
}

@test "IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "container has the correct build arguments" {
    test_container_uses_the_correct_ioc_repo

    test_motorpigcs2_uses_the_correct_branch E-754
}

@test "post IOC start command has been added to st.cmd" {
    run docker exec apx1 cat st.cmd
    assert_output -p "< post.cfg"
}

@test "post IOC start file is in the container" {
    run docker exec apx1 ls
    assert_output -p "post.cfg"
}

@test "ioc can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray apx1
}

@test "ioc logs its screen session" {
    test_ioc_logs_screen_session_into_folder apx1 $GALIL_WORKDIR
}

@test "synApp module folders are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray apx1 $GALIL_IOC_FOLDER
}

@test "container has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port apx1 $EPICS_CA_SERVER_PORT
}

@test "apx1 does not have support for the galil3 motor" {
    CONTAINER=apx1

    # Galil3 iocsh is not called
    run docker exec $CONTAINER cat st.cmd
    refute_output -p "galil_3.cfg"
}

# bats file_tags=galil3
@test "apx1-apex-1519 has support for the galil3 motor" {
    CONTAINER=apx1-apex-1519

    # Galil3 iocsh is called
    run docker exec $CONTAINER cat st.cmd
    assert_output -p "galil_3.cfg"
}