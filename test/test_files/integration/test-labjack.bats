#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash
load $PROJECT_ROOT/test/test_helper/common-hardware-helpers.bash

# bats file_tags=hardware

setup_file() {
    export IOC_PREFIX=LabJackT7_1
    export CONTAINER_NAME=labjack

    export MODEL="T7"
    export SERIAL="470030709"
}

@test "Devices are connected and can be pinged" {
    run ping -c 1 $LABJACK_IP
}

@test "container can see the device" {
    skip "Install ping into the docker image"
    run docker exec $CONTAINER_NAME bash -c "ping -c 1 $LABJACK_IP"
}

@test "Labjack SDK can see the device" {
    run docker exec labjack "../../bin/linux-x86_64/LabJackShowDevices"
    assert_output -p $LABJACK_IP
}

@test "IOC is running" {
    CONTAINER_NAME=$CONTAINER_NAME
    IOC=$CONTAINER_NAME
    test_ioc_is_running CONTAINER_NAME IOC
}

@test "IOC is connected to the correct camera" {
    run caget -t $IOC_PREFIX:ModelName
    assert_output $MODEL

    run caget -t $IOC_PREFIX:SerialNumber
    assert_output $SERIAL
}