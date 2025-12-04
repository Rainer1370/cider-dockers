#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash
load $PROJECT_ROOT/test/test_helper/common-hardware-helpers.bash

# bats file_tags=hardware
setup_file() {
    export ANDOR_IOC_PREFIX=ANDOR1
    export SHADOBOX_IOC_PREFIX=TELE1
    export SHADOBOX_SUBNET_IP=10.0.1.20
    export DEVICES=$(./operate_machine.sh config --services | grep -v base | grep -v epics)
}

# bats file_tags=common
@test "all containers are running" {
    run docker ps

    for device in ${DEVICES[@]}; do
        assert_output -p $device
    done
}

@test "all containers were created using the correct compose file" {
    MACHINE=$(grep MACHINE $SETTINGS_FILE | awk -F= '{print $2}')

    for device in ${DEVICES[@]}; do
        run docker inspect $device
        assert_output -p "compose.$MACHINE.yml"
    done
}

# bats test_tags=connection
@test "Network interface uses LINUX_IP, making IOCs use its IP address instead of localhost" {
    run ip addr
    assert_output -p $LINUX_IP
}

# TODO: Check health status instead when healthchecks are implemented
# TODO: Also check all IOCs in the container instead of the just the main one (e.g. tomoscan)
@test "all IOCs are running" {
    for device in ${DEVICES[@]}; do
        # Skip devices that don't run IOCs as a background service
        # TODO: Don't skip excillum when it works
        if [[ $device == "archiver" || $device == "imagej" || $device == "medm" || $device == "excillum" ]]; then
            continue
        fi

        echo "Checking $device IOC is running"
        telnet_port=$(docker exec $device printenv EPICS_CA_SERVER_PORT)
        test_ioc_is_running $telnet_port
    done
}

@test "All IOCs can communicate with each other" {
    test_all_containers_can_communicate_with_each_other
}

@test "All IOCs have use their correct port" {
    declare -A component_to_pv=(
        # Motors
        ["apx1"]=DMC01:A
        ["pxm1"]=DMC01:A
        ["xrf1"]=DMC01:A
        # Detectors
        ["andor"]=ANDOR1:cam1:StatusMessage_RBV
        ["manta"]=MANTA1:cam1:StatusMessage_RBV
        ["manta-safety"]=MANTA2:cam1:StatusMessage_RBV
        ["qd"]=XSPRESS3-EXAMPLE:det1:StatusMessage_RBV
        ["shadobox"]=TELE1:cam1:StatusMessage_RBV
        # Others
        ["labjack"]=LabJackT7_1:SerialNumber
        ["meer"]=meer0:DeviceStatus_RBV
    )

    for component in ${DEVICES[@]}; do
        # Ignore components that don't host IOCs
        # TODO: Don't skip excillum when it works
        # TODO: Don't skip meer when we figure out how to grab its prefix to get its PV
        if [[ $component == "archiver" || $component == "imagej" || $component == "medm" || $component == "excillum" || $component == "meer" ]]; then
            continue
        fi

        pv=${component_to_pv[$component]}
        echo "Component: $component: $pv"
        
        ioc_port=$(docker exec $component printenv EPICS_CA_SERVER_PORT)

        # Check that the IOC is using the correct port
        run cainfo $pv
        assert_output -p "10.0.0.20:$ioc_port"
    done
}

# bats file_tags=services
@test "sigray_iocs.service is present and functioning" {
    run bash -c "systemctl list-units --type=service | grep sigray_iocs.service"
    assert_output -p "active"
    assert_output -p "running" || assert_output -p "exited"
}

# bats test_tags=connection
@test "can ping galils" {
    test_ping_ip_address $GALIL_1_IP
    test_ping_ip_address $GALIL_2_IP
    test_ping_ip_address $GALIL_3_IP
    test_ping_ip_address $GALIL_4_IP
}

# bats file_tags=shadobox
# bats test_tags=connection
@test "can ping shadobox IP address" {
    test_ping_ip_address $SHADOBOX_IP
}

# bats test_tags=connection
@test "shadobox ethernet port is correct for jumbo packets" {
    run bash -c "ip addr | grep $SHADOBOX_SUBNET_IP"
    assert_output -p $SHADOBOX_ETHERNET_PORT
}

@test "shadobox was able to obtain pixel size and geo magnification" {
    test_container_has_valid_pixel_size_and_geo_magnification $SHADOBOX_IOC_PREFIX
}

@test "shadobox serial number matches config file" {
    test_serial_number_matches_config_file SBOX_SN $SHADOBOX_IOC_PREFIX
}

@test "shadobox hdf5 filepath is /data1 and valid" {
    test_hdf5_filepath_is_data_and_valid $SHADOBOX_IOC_PREFIX
}

@test "shadobox xml file paths are correct and valid" {
    test_xml_file_paths_are_correct $SHADOBOX_IOC_PREFIX Shadobox
}

@test "shadobox bad pixel file is correct and exists" {
    defect_file="/opt/epics/synApps/support/areaDetector-R3-14/ADTeledyne/iocs/teledyneIOC/../../teledyneSupport/defect_correction_data/defect_files/${SBOX_SN}/Pixel_Map.json"
    
    run caget -tS $SHADOBOX_IOC_PREFIX:BadPix1:FileName
    assert_output $defect_file

    run docker exec shadobox ls $defect_file
    assert_success
}

@test "shadobox trigger mode is Snapshot" {
    run caget -t $SHADOBOX_IOC_PREFIX:cam1:ShadTrigMode
    assert_output "Snapshot"
}

@test "shadobox saved scan is owned by user sigray" {
    test_saved_scan_is_owned_by_user_sigray $SHADOBOX_IOC_PREFIX
}

# bats file_tags=andor
@test "andor was able to obtain pixel size and geo magnification" {
    test_container_has_valid_pixel_size_and_geo_magnification $ANDOR_IOC_PREFIX
}

@test "andor serial number matches config file" {
    test_serial_number_matches_config_file ANDOR_SN $ANDOR_IOC_PREFIX
}

@test "andor hdf5 filepath is /data and valid" {
    test_hdf5_filepath_is_data_and_valid $ANDOR_IOC_PREFIX
}

@test "andor xml file paths are correct and valid" {
    test_xml_file_paths_are_correct $ANDOR_IOC_PREFIX Andor
}

@test "andor saved scan is owned by user sigray" {
    test_saved_scan_is_owned_by_user_sigray $ANDOR_IOC_PREFIX
}

# bats file_tags=meer
@test "meer is on" {
    # Get the meer prefix
    declare -A machine_to_meer_prefix
    machine_to_meer_prefix=(
        ["demo"]=pxm1
        ["gen2"]=meer
        ["apex-1519"]=apx1
        ["apex-1520"]=apx1
        ["utah"]="MX-4124:MEER"
    )
    meer_prefix=${machine_to_meer_prefix[$MACHINE]}

    for i in {1..3}; do
        run caget -t $meer_prefix:meer$i:DeviceStatus_RBV.VAL
        assert_output "Run"

        run caget -t $meer_prefix:meer$i:Ch1:ObjectTemp_RBV.VAL
        assert_success
        refute_output "0"
        refute_output --regex "^0"
    done
}

# bats file_tags=manta
# bats test_tags=connection
@test "can ping manta IP address" {
    test_ping_ip_address $MANTA_ALIGN_IP
}

@test "manta is connected" {
    machine_uses_manta=$(echo $DEVICES | grep manta)

    # Only run this test if manta is in the list of devices
    if [[ $machine_uses_manta == *manta* ]]; then
        run caget -t MANTA1:cam1:Model_RBV
        assert_success
        refute_output "Unknown"
    fi
}

# bats file_tags=manta-safety
@test "can ping manta safety IP address" {
    test_ping_ip_address $MANTA_SAFETY_IP
}

@test "manta-safety is connected" {
    machine_uses_manta=$(echo $DEVICES | grep manta-safety)

    # Only run this test if manta is in the list of devices
    if [[ $machine_uses_manta == *manta-safety* ]]; then
        run caget -t MANTA2:cam1:Model_RBV
        assert_success
        refute_output "Unknown"
    fi
}


# bats file_tags=pxm1
@test "pxm1 save data folder has the correct permissions" {
    run caget -t pxm1:saveData_fileSystem
    assert_output "/data1/mdaFiles"

    run caget -t pxm1:saveData_message
    assert_output "saveData OK"
}

# bats file_tags=apx1
@test "apx1 post IOC start PV has been set" {
    # run docker exec apx1 caget -t DMC01:A_AMPGAIN_CMD
    run caget -t DMC01:A_AMPGAIN_CMD
    assert_output "Three"
}

# bats file_tags=qd
@test "qd hdf5 paths are correct" {
    run caget -t XSPRESS3-EXAMPLE:HDF1:NDAttributesStatus
    assert_output "Attributes file OK"

    run caget -t XSPRESS3-EXAMPLE:HDF1:XMLValid_RBV
    assert_output "Yes"
}

# bats file_tags=ximea
@test "ximea hdf5 paths are correct" {
    # run caget -t RD0001:HDF1:NDAttributesStatus
    run caget -t RD0001:cam1:NDAttributesStatus
    assert_output "Attributes file OK"

    run caget -t RD0001:HDF1:XMLValid_RBV
    assert_output "Yes"
}

@test "ximea bad pixel file is correct and exists" {
    defect_file=/opt/epics/ximea/defect_files/$XIMEA_SERIAL/Pixel_Map.json
    
    run caget -tS RD0001:BadPix1:FileName
    assert_output $defect_file

    run docker exec ximea ls $defect_file
    assert_success
}

@test "ioc EPICS_CA_MAX_ARRAY_BYTES is large enough for the data" {
    # Using cainfo to get the element count and comparing the IOC's variable would be faster, but I can't get the bash integer comparison to work
    run caget -t RD0001:image1:ArrayData
    refute_output -p "The requested data transfer is greater than available memory or EPICS_CA_MAX_ARRAY_BYTES"
}