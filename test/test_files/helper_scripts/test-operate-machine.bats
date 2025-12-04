#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export BASE_MACHINE="machines/compose.base-machine.yml"
}

test_operate_machine_works() {
    machine=$1

    run bash -c "./operate_machine.sh -m $machine config | head -n 1"
    assert_line "docker compose -f $BASE_MACHINE -f ./machines/compose.$machine.yml config"
}

@test "operate machine defaults to the machine defined in the settings file" {
    # MACHINE=$(grep MACHINE $SETTINGS_FILE | awk -F= '{print $2}')
    
    run bash -c "./operate_machine.sh config | head -n 1"
    test_operate_machine_works $MACHINE
}

@test "operate machine fails if the passed in machine does not have a file" {
    run bash -c "./operate_machine.sh -m bad config"
    assert_failure
}

@test "operate demo machine works" {
    test_operate_machine_works demo
}

@test "operate manch machine works" {
    test_operate_machine_works manch
}

@test "operate gen2 machine works" {
    test_operate_machine_works gen2
}

@test "operate base-components works" {
    test_operate_machine_works base-components
}

@test "compose files mount data folders at /opt/epics/iocData" {
    run bash -c "./operate_machine.sh config | grep source"
    assert_output -p "/opt/epics/iocData"
    refute_output -p "test/output/iocData"

}

@test "-t flag causes compose files to mount data folders at ./test/output/iocData" {
    run bash -c "./operate_machine.sh -t config | grep source"
    assert_output -p "test/output/iocData"
    refute_output -p "/opt/epics/iocData"
}

@test "compose.base-components.yml includes all containers with base images" {
    NUM_BASE_IMAGES=$(grep --recursive "components" -e "-base:" | wc -l)
    NUM_SERVICES=$(./operate_machine.sh -m base-components config | grep container_name | grep base | wc -l)
    assert_equal $NUM_BASE_IMAGES $NUM_SERVICES
}