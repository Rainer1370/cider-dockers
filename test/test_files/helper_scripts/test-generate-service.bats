#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    # Setup some variables
    export TEST_MACHINE="test_service_machine"

    export MACHINE_SETTINGS_FOLDER="settings/machines"
    export TEST_MACHINE_FOLDER="$MACHINE_SETTINGS_FOLDER/${TEST_MACHINE}"

    export SERVICE_FILE="$TEST_MACHINE_FOLDER/service.sh"
    export MACHINE_FILE="$TEST_MACHINE_FOLDER/compose.yml"

    export ETHERNET_PORT=\$SHADOBOX_ETHERNET_PORT
}

setup() {
    # Temporarily create a fake machine file for the service
    mkdir -p $TEST_MACHINE_FOLDER

    machine_to_copy=settings/machines/mx-4127
    cp $machine_to_copy/environment.config $TEST_MACHINE_FOLDER

    default_relative="../components"
    new_relative=$(realpath --relative-to=$TEST_MACHINE_FOLDER $CIDER_REPO/components)
    test_machine="machines/compose.demo.yml"
    sed "s#${default_relative}#${new_relative}#g" $test_machine > $MACHINE_FILE
    ./scripts/generate_service.sh $TEST_MACHINE
}

teardown() {
    rm -rf $TEST_MACHINE_FOLDER
}


@test "no file will be created if the machine compose file does not exist" {
    ./scripts/generate_service.sh bad
    run bash -c "ls machine_service-files/bad_service.sh"
    assert_failure
}

# bats test_tags=test
@test "service file is generated" {
    run ls $SERVICE_FILE
    assert_output $SERVICE_FILE
}

@test "service sources base_environment.config" {
    run cat $SERVICE_FILE
    assert_line "source \$CIDER_REPO/settings/base_environment.config"
}

@test "include service commands for devices defined by the base machine" {
    skip "base machine only has archiver, which doesn't have a service"
    # Have to use grep because cat command seems to freeze the test
    run cat $SERVICE_FILE
    assert_line -p "archiver"
}

@test "include service commands for devices defined by the specific machine" {
    run cat $SERVICE_FILE
    assert_line -p "andor"
    assert_line -p "medm"
    assert_line -p "shadobox"
}

@test "exclude devices that do not have service files to call" {
    run cat $SERVICE_FILE
    refute_line -p "archiver/service.sh"
    refute_line -p "manta/service.sh"
    refute_line -p "meer/service.sh"
}

@test "includes a call to start the machine" {
    run cat $SERVICE_FILE
    assert_line "./operate_machine.sh start"
}

@test "regenerating the service will clear the service before adding commands" {
    expected_contents=$(cat $SERVICE_FILE)
    ./scripts/generate_service.sh test

    # Have to use quotes so assert_equal views these as two args despite spaces
    assert_equal "$(cat $SERVICE_FILE)" "$expected_contents"
}

@test "shadobox service uses the SHADOBOX_ETHERNET_PORT from settings" {
    run bash -c "cat $SERVICE_FILE | grep shadobox"
    assert_output -p "\$SHADOBOX_ETHERNET_PORT"
}

@test "Existing generated services are up to date" {
    all_machines=$(find $MACHINE_SETTINGS_FOLDER -mindepth 1 -maxdepth 1 -type d -exec basename {} \;)
    for machine in $all_machines; do
        if [[ $machine != "base_machine" && $machine != *"test"* ]]; then
            echo $machine
            machine_folder="$MACHINE_SETTINGS_FOLDER/$machine"

            machine_compose_file="$machine_folder/compose.yml"
            cp $machine_compose_file $MACHINE_FILE

            ./scripts/generate_service.sh $TEST_MACHINE

            run diff $SERVICE_FILE "$machine_folder/service.sh"
            assert_output ""
        fi
    done
}