#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash
load $PROJECT_ROOT/test/test_helper/common-hardware-helpers.bash

# bats file_tags=hardware

setup_file() {
    export ANODE_X_PV="DMC01:G"
    export ANODE_Z_PV="DMC01:H"
}

@test "srps only has 4 meers" {
    # Check meer4 doesn't exist    
}

@test "srps only has 2 galils" {
    # Check Galil3 and Galil4 don't exist
    # Check DMC03 and DMC04 doesn't exist
}

@test "srps loads db with correct Anode motor PVs" {
    run docker exec pxm1 bash -c "cat /opt/epics/synApps/iocs/pxm1/iocBoot/iocpxm1/srps.cmd | grep srps.db"
    assert_output -p "AnodeX=$ANODE_X_PV"
    assert_output -p "AnodeZ=$ANODE_Z_PV"
}

@test "srps runs state notation program with correct anode motor PVs" {
    run docker exec pxm1 bash -c "cat /opt/epics/synApps/iocs/pxm1/pxm1App/src/srps.st | grep 'program srps'"
    assert_output -p "AnodeXPV=$ANODE_X_PV"
    assert_output -p "AnodeZPV=$ANODE_Z_PV"
}

@test "srps reads values from the txt configuration file" {
    # Check that the file is read by making sure default values aren't used
    run caget -t pxm1:srps:Material_RBV.VAL
    refute_output -p "Dummy 1"

    run caget -t pxm1:srps:MaxVoltage_RBV.VAL
    refute_output "0"

    run caget -t pxm1:srps:MaxVoltage_RBV.VAL
    refute_output "0"

    run caget -t pxm1:srps:G1.VAL
    refute_output "0"

    run caget -t pxm1:srps:G3.VAL
    refute_output "0"
}

@test "srps txt configuration uses micrometers for anode motors" {
    run docker exec pxm1 bash -c "cat /opt/epics/synApps/iocs/pxm1/pxm1App/src/srps.txt"
    assert_output -p "AnodeX(um)"
    assert_output -p "AnodeZ(um)"
}
