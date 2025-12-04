#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash
load $PROJECT_ROOT/test/test_helper/common-hardware-helpers.bash

# bats file_tags=hardware

setup_file() {
    export CAMERA=PHOTONIC1:cam1
    export IMAGE=PHOTONIC1:image1
    export IOC_PREFIX=PHOTONIC1
}

@test "IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "NDPluginStdArrays plugin is enabled" {
    run caget -t $IMAGE:EnableCallbacks_RBV
    assert_output "Enable"
}

@test "Camera and image data types match" {
    camera_datatype=$(caget -t $CAMERA:DataType_RBV)
    image_datatype=$(caget -t $IMAGE:DataType_RBV)
    assert_equal $camera_datatype $image_datatype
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
    test_xml_file_paths_are_correct $IOC_PREFIX PS
}

@test "photonic saved scan is owned by user sigray" {
    EXPOSURE_TIME=0.5
    caput PHOTONIC1:cam1:GC_ExposureTimeRaw ${EXPOSURE_TIME}e6

    test_saved_scan_is_owned_by_user_sigray $IOC_PREFIX
}
