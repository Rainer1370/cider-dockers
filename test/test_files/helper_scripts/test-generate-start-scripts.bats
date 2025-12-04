#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    # Setup some variables
    export MACHINE_NAME="test_start_scripts_machine"
    export MACHINE_FILE="machines/compose.$MACHINE_NAME.yml"
    export TEST_FOLDER="test/output/start_scripts"
    export SCRIPT_FOLDER="$TEST_FOLDER/test_script_folder"
    
    cp machines/compose.demo.yml $MACHINE_FILE
}

teardown_file() {
    rm $MACHINE_FILE
}

setup() {
    # Temporarily create a fake machine file for the service
    ./scripts/generate_start_scripts.sh -m $MACHINE_NAME -p $SCRIPT_FOLDER
}

teardown() {
    rm -rf $TEST_FOLDER
}


@test "no files will be created if the machine compose file does not exist" {
    run ./scripts/generate_start_scripts.sh -m bad -p $TEST_FOLDER/bad_folder
    assert_failure
    
    run ls $TEST_FOLDER/bad_folder
    assert_failure
}

@test "script folder is created" {
    run ls $SCRIPT_FOLDER
    assert_success
}

@test "scripts are created for devices defined by the base machine" {
    run ls $SCRIPT_FOLDER
    assert_output -p "archiver"
}

@test "scripts are created for devices defined by the specific machine" {
    run ls $SCRIPT_FOLDER
    assert_line -p "andor"
    assert_line -p "medm"
    assert_line -p "shadobox"
}

@test "scripts are created for portainer" {
    run ls $SCRIPT_FOLDER
    assert_line -p "portainer"
}

@test "generated start_scripts includes a call to move into cider-dockers so it can be called anywhere" {
    run cat $SCRIPT_FOLDER/start_pxm1.sh
    assert_line "cd $CIDER_REPO"
}

@test "generated start script includes a call to (re)start the specified machine's device" {
    run cat $SCRIPT_FOLDER/start_pxm1.sh
    assert_line "./operate_machine.sh -m $MACHINE_NAME up -d --force-recreate --no-deps pxm1"
}

@test "not specifying a machine will generate start scripts for the current machine" {
    ./scripts/generate_start_scripts.sh -p $TEST_FOLDER/default_scripts
    run cat $TEST_FOLDER/default_scripts/start_pxm1.sh
    assert_line "./operate_machine.sh -m $MACHINE_NAME up -d --force-recreate --no-deps pxm1"
}

@test "start the system setting's machine's device" {
    skip "Skip until we have caches for device docker image; otherwise helper script tests take too long"
    ./$SCRIPT_FOLDER/start_pxm1.sh

    test_ioc_is_running $PXM1_PORT

    run bash -c "docker ps"
    assert_output -p "pxm1:$TAG-gen1"
}