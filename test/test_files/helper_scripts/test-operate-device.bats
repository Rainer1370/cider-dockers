#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

test_operate_all_device_services() {
    DEVICE=$1
    SERVICE=all

    run bash -c "./operate_device.sh $DEVICE $SERVICE config | head -n 1"
    assert_success
    assert_output "docker compose -f components/$DEVICE/compose.yml config"
}

test_operate_a_single_device_service() {
    DEVICE=$1
    SERVICE=$2

    run bash -c "./operate_device.sh $DEVICE $SERVICE config | head -n 1"
    assert_success
    assert_output "docker compose -f components/$DEVICE/compose.yml config $SERVICE"
}

test_operate_device_down() {
    DEVICE=$1

    ./operate_device.sh $DEVICE down
    run bash -c "docker ps | grep $DEVICE | wc -l"
    assert_output 0
}

@test "operate all device service generates a command for all services" {
    test_operate_all_device_services shadobox
}

@test "operate one device service generates a command for one service" {
    test_operate_a_single_device_service shadobox shadobox-manch
}

@test "operate all services of a device with only one service generates a command for all services" {
    test_operate_all_device_services manta
}

@test "operate one device service with only one service generates a command for one service" {
    test_operate_a_single_device_service manta manta-align
}

@test "operate all devices operates on all device variations" {
    DEVICE=shadobox

    run bash -c "./operate_device.sh $DEVICE all config | grep container_name | wc -l"
    assert_output $(cat components/shadobox/compose.yml | grep container_name | wc -l)
}

@test "operate one device only operates on the specified variation" {
    device=shadobox
    service=shadobox-gen1

    test_command="./operate_device.sh $device $service config | grep container_name"
    run bash -c "$test_command | wc -l"
    assert_output 2

    run $test_command
    assert_output -p "shadobox-gen1"
    assert_output -p "shadobox-base"
}

@test "device image gets tagged with latest commit version" {
    DEVICE=shadobox
    SERVICE=shadobox-gen1

    run bash -c "./operate_device.sh $DEVICE $SERVICE config | grep image"
    assert_output -p "sigray/shadobox:$TAG-gen1"
}

@test "compose files mount data folders at /opt/epics/iocData" {
    DEVICE=shadobox
    SERVICE=shadobox-gen1

    run bash -c "./operate_device.sh $DEVICE $SERVICE config | grep source"
    assert_output -p "/opt/epics/iocData"
    refute_output -p "test/output/iocData"
}

@test "-t flag causes compose files to mount data folders at ./test/output/iocData" {
    DEVICE=shadobox
    SERVICE=shadobox-gen1
    
    run bash -c "./operate_device.sh -t $DEVICE $SERVICE config | grep source"
    assert_output -p "test/output/iocData"
    refute_output -p "/opt/epics/iocData"
}