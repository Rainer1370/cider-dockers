#!/usr/bin/env bash

# Tests using these functions should all have the hardware tag
declare -g -A container_to_test_pv
container_to_test_pv=(
    ["pmx1"]=DMC01
    ["andor"]=ANDOR1:cam1:SerialNumber_RBV
    ["shadobox"]=TELE1:cam1:SerialNumber_RBV
)

caput_and_verify() {
    PV_NAME=$1
    VALUE=$2

    caput $PV_NAME $VALUE
    run caget -t $PV_NAME\_RBV
    assert_output $VALUE
}

caput_and_verify_strings() {
    PV=$1
    STRING=$2

    caput -St $PV $STRING

    # Check the RBV to ensure the string was set
    run caget -St $PV
    assert_output $STRING
}

test_ping_ip_address() {
    ip_address=$1
    ping -c 1 $ip_address
    run echo $?
    assert_output 0
}

test_container_has_valid_pixel_size_and_geo_magnification() {
    # This usually only fails when the andor/shadobox starts before pxm1
    IOC_name=$1

    run caget -t $IOC_name:cam1:pixel_size_x
    assert_success
    refute_output "inf"

    run caget -t $IOC_name:cam1:pixel_size_y
    assert_success
    refute_output "inf"

    # geo_mag should not be a negative number
    run caget -t $IOC_name:cam1:geo_mag
    assert_success
    refute_output --regexp "^-"

}

test_serial_number_matches_config_file() {
    SERIAL_NUMBER_VARIABLE=$1
    IOC_PREFIX=$2

    serial_number=$(grep $SERIAL_NUMBER_VARIABLE $SETTINGS_FILE | awk -F= '{print $2}')

    run caget -t $IOC_PREFIX:cam1:SerialNumber_RBV
    assert_output $serial_number
}

test_hdf5_directory_exists() {
    IOC_PREFIX=$1

    # Allow sure EPICS to create folders
    run caget -t $IOC_PREFIX:HDF1:CreateDirectory
    assert_output 1

    run caget -t $IOC_PREFIX:HDF1:FilePathExists_RBV
    assert_output "Yes"
}

test_hdf5_filepath_is_data_and_valid() {
    IOC_PREFIX=$1

    # Check that the path starts in the /data drive
    run caget -St $IOC_PREFIX:HDF1:FilePath    
    assert_output -p "/data1"

    test_hdf5_directory_exists $IOC_PREFIX
}

test_xml_file_paths_are_correct() {
    IOC_PREFIX=$1
    XML_PREFIX=$2

    run caget -St $IOC_PREFIX:HDF1:XMLFileName
    assert_output "/opt/epics/${XML_PREFIX}_XRM_Structure.xml"

    run caget -t $IOC_PREFIX:HDF1:XMLValid_RBV
    assert_output "Yes"

    run caget -St $IOC_PREFIX:cam1:NDAttributesFile
    assert_output -p "/opt/epics/${XML_PREFIX}_XRM_Attributes.xml"

    run caget -t $IOC_PREFIX:cam1:NDAttributesStatus
    assert_output "Attributes file OK"
}

save_hdf5_scan() {
    IOC_PREFIX=$1

    HDF5_PREFIX=$IOC_PREFIX:HDF1
    CAM1_PREFIX=$IOC_PREFIX:cam1

    # Set the folder and file names of this test
    FOLDER_PV="$HDF5_PREFIX:FilePath"
    TODAY_DATE=$(date '+%Y%m%d')
    FOLDER="/data1/${TODAY_DATE}/${TODAY_DATE}_integration_test"
    caput_and_verify_strings $FOLDER_PV $FOLDER

    FILENAME_PV="$HDF5_PREFIX:FileName"
    FILENAME="scan_test"
    caput_and_verify_strings $FILENAME_PV $FILENAME

    # Allow HDF5 to start capturing without requiring at least one acquisition be run to get the array size
    caput_and_verify $HDF5_PREFIX:LazyOpen Yes

    test_hdf5_directory_exists $IOC_PREFIX

    # Set it to a low capture number and exposure time to reduce test time
    NUM_CAPTURE=5
    caput_and_verify $HDF5_PREFIX:NumCapture $NUM_CAPTURE

    EXPOSURE_TIME=0.5
    caput_and_verify $CAM1_PREFIX:AcquireTime $EXPOSURE_TIME

    ACQUIRE_TIME=0.5
    caput_and_verify $CAM1_PREFIX:AcquirePeriod $ACQUIRE_TIME

    # Start continuously acquiring data
    caput_and_verify $CAM1_PREFIX:ImageMode Continuous
    caput $CAM1_PREFIX:Acquire Acquire
    run caget -t $CAM1_PREFIX:DetectorState_RBV
    # sleep 1s
    assert_output "Acquire"

    # Start capturing to the file
    caput $HDF5_PREFIX:Capture Capture

    # Ensure there are no errors
    run caget -St $HDF5_PREFIX:WriteMessage
    refute_output -p "Error"

    # Check that capture actually started
    run caget -t $HDF5_PREFIX:Capture_RBV
    assert_output "Capturing"

    # Wait until the acquisition is complete
    TOTAL_CAPTURE_TIME=$(echo "$NUM_CAPTURE * ($EXPOSURE_TIME + $ACQUIRE_TIME)" | bc)
    sleep $TOTAL_CAPTURE_TIME

    # Stop acquiring data and stop capturing
    caput $CAM1_PREFIX:Acquire Done
    caput $HDF5_PREFIX:Capture Done

    # Check that it's done
    sleep 1s

    run caget -t $CAM1_PREFIX:AcquireBusy
    assert_output "Done"

    run caget -t $HDF5_PREFIX:Capture_RBV
    assert_output "Done"

    # Check that we captured the correct amount
    run caget -t $HDF5_PREFIX:NumCaptured_RBV
    assert_output $NUM_CAPTURE
}

test_saved_scan_is_owned_by_user_sigray() {
    IOC_PREFIX=$1
    save_hdf5_scan $IOC_PREFIX

    # Saved scan exists
    run caget -St $IOC_PREFIX:HDF1:FullFileName_RBV
    assert_output $filepath

    run ls -l $filepath
    assert_output -p "sigray sigray"
}

test_all_containers_can_communicate_with_each_other() {
    all_containers=$(./operate_machine.sh config | grep container_name | awk '{print $2}')

    # Check that each source container can view PVs from all target containers
    for source_container in $all_containers; do
        for target_container in $all_containers; do
            PV=${container_to_test_pv[$target_container]}

            if [[ $PV -ne "" ]]; then
                run docker exec $source_container bash -c "caget $PV"
                assert_success
                refute_output ""
            fi
        done
    done
}
