#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash
load $PROJECT_ROOT/test/test_helper/common-hardware-helpers.bash

# bats file_tags=hardware

setup_file() {
    export CAMERA=ANDOR1:cam1
    export IMAGE=ANDOR1:image1
    export IOC_PREFIX=ANDOR1
    export CONTAINER_NAME=andor
    export EPICS_CA_SERVER_PORT=$ANDOR_PORT

    export MODEL=MARANA-4BV6X
    export SERIAL=CSC-00776
}

@test "IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "host PC can see the usb" {
    run lsusb
    assert_output -p "Andor"
}

@test "container can see the usb" {
    run docker exec $CONTAINER_NAME bash -c "lsusb"
    assert_output -p "Andor"
}

@test "sdk can see the camera with listdevices example script" {
    # We won't be able to see the camera name because the IOC is already connected, but if there are 3 listed cameras, we know 1 is it and 2 are simulated cameras
    run docker exec andor bash -c "/opt/epics/synApps/support/areaDetector-master/ADAndor3/andor3Support/sdk/andor/examples/listdevices/listdevices"
    assert_output -p "Found 3 Devices"
}

@test "IOC is connected to the correct camera" {
    run caget -t ANDOR1:cam1:Model_RBV
    assert_output $MODEL

    run caget -t ANDOR1:cam1:SerialNumber
    assert_output $SERIAL
}

@test "NDPluginStdArrays plugin is enabled" {
    run caget -t $IMAGE:EnableCallbacks_RBV
    assert_output "Enable"
}

@test "Image array is large enough to hold the max number of elements" {
    image_size=$(caget -t $IMAGE:ArrayData.NELM)

    xsize=$(caget -t $CAMERA:MaxSizeX_RBV)
    ysize=$(caget -t $CAMERA:MaxSizeY_RBV)
    numColorChannels=3 # RGB

    max_num_elements=$(($xsize * $ysize * $numColorChannels))
    max_num_elements=$(printf "%.5e" $max_num_elements)

    assert_equal $image_size $max_num_elements
}

@test "hdf5 filepath is /data and valid" {
    test_hdf5_filepath_is_data_and_valid $IOC_PREFIX
}

@test "xml file paths are correct and valid" {
    test_xml_file_paths_are_correct $IOC_PREFIX Andor
}

@test "photonic saved scan is owned by user sigray" {
    test_saved_scan_is_owned_by_user_sigray $IOC_PREFIX
}
