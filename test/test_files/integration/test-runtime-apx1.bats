#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash
load $PROJECT_ROOT/test/test_helper/common-hardware-helpers.bash

# bats file_tags=hardware

setup_file() {
    SPIIPLUS_IP="10.0.0.57 701"
    MEER_USB_PREFIX="/dev/meer"
    export EPICS_CA_SERVER_PORT=$PXM1_PORT
}

@test "Devices are connected and can be pinged" {
    run ping -c 1 $GALIL_1_IP
    run ping -c 1 $GALIL_2_IP
    run ping -c 1 $GALIL_3_IP
    run ping -c 1 $SPIIPLUS_IP
}

@test "host PC can see the meer usb" {
    run ls ${MEER_USB_PREFIX}*
    refute_output ""
    assert_output -p "meer0"
    assert_output -p "meer1"
    assert_output -p "meer2"
}

# bats file_tags=apx1
@test "IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "apx1 does not have support for the galil3 motor" {
    CONTAINER=apx1

    # DMC03 PVs are not created
    run docker exec $CONTAINER cat dbl-all.txt
    refute_output -p "DMC03"

    # DMC03 is not in autosave
    run docker exec $CONTAINER cat autosave/auto_positions.sav
    refute_output -p "DMC03"
}

# bats file_tags=apx1-apex-1519
@test "IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "apx1-apex-1519 has support for the galil3 motor" {
    CONTAINER=apx1-apex-1519

    # DMC03 PVs are created
    run docker exec $CONTAINER cat dbl-all.txt
    assert_output -p "DMC03"

    # DMC03 is in autosave
    run docker exec $CONTAINER cat autosave/auto_positions.sav
    assert_output -p "DMC03"
}

# bats file_tags=apex-1519
@test "apx1-apex-1519 post.cfg PVs have been set" {
    run docker exec apx1 caget -t DMC01:A_AMPGAIN_CMD
    run caget -t DMC01:A_AMPGAIN_CMD
    assert_output "Three"

    caput DMC03:SEND_STR_CMD KDA=?
    run caget -St DMC03:SEND_STR_MON
    assert_output -p 80

    caput DMC03:SEND_STR_CMD KPA=?
    run caget -St DMC03:SEND_STR_MON
    assert_output -p 22

    caput DMC03:SEND_STR_CMD KIA=?
    run caget -St DMC03:SEND_STR_MON
    assert_output -p 0.25

    caput DMC03:SEND_STR_CMD AGA=?
    run caget -St DMC03:SEND_STR_MON
    assert_output -p 2
}