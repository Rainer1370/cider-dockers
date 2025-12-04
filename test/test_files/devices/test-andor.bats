#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export IOC_PREFIX=ANDOR1
    export IOC_FOLDER=/opt/epics/synApps/support/areaDetector-master/ADAndor
    export IOC_WORKDIR=$IOC_FOLDER/iocs/andorIOC/iocBoot/iocAndor
    export EPICS_CA_SERVER_PORT=$(grep ANDOR_PORT $BASE_ENV_FILE | awk -F= '{print $2}')

    start_devices andor andor-gen1 gen1
    start_devices andor andor-gen2 gen2
}

teardown_file() {
    stop_devices andor
}

@test "variations do not share common files" {
    test_variation_folders_do_not_share_common_files andor common gen1 gen2 chroma utah
}

@test "variation folders contains the same files as their submodule" {
    test_variation_folder_contains_the_same_files_as_its_submodule andor gen1 andorprisma_docker
    test_variation_folder_contains_the_same_files_as_its_submodule andor gen2 andor_pxrm_gen2
}

# bats file_tags=gen1
@test "gen1 IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "gen1 has no defect folder" {
    run docker exec andor-gen1 ls /opt/epics/synApps/support/areaDetector-master/ADAndor/andorSupport

    # Make sure test doesn't pass when the folder doesn't exist
    assert_success
    refute_output ""

    refute_output -p "defect_correction_data"
}

@test "gen1 loads camera_properties.iocsh in st.cmd" {
    run bash -c "docker exec andor-gen1 grep commonPlugins st.cmd -A1"
    assert_output --partial "camera_properties.iocsh"
}

@test "gen1 can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray andor-gen1
}

@test "gen1 logs its screen session" {
    test_ioc_logs_screen_session_into_folder andor-gen1 $IOC_WORKDIR
}

@test "gen1 synApp module folders files are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray andor-gen1 $IOC_FOLDER
}

@test "gen1 has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port andor-gen1 $EPICS_CA_SERVER_PORT
}

@test "gen1 loaded in camera_properties.db" {
    # Check that geo_mag PV was created
    run docker exec andor-gen1 cat all_pvs.txt
    assert_output -p "geo_mag"
}

# bats file_tags=gen2
@test "gen2 IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "gen2 does not generate a pixel map because it does not have a defect correction file" {
    run bash -c "docker exec andor-gen2 ls /opt/epics/synApps/support/areaDetector-master/ADAndor/andorSupport/defect_correction_data"
    assert_output --partial "21709"
    refute_output --partial "This_Pixel_Map.json"
}

@test "gen2 does not load camera_properties.iocsh in st.cmd" {
    # Check the line after commonPlugins because we gen1 adds in the iocsh after it in the Dockerfile
    run bash -c "docker exec andor-gen2 grep commonPlugins st.cmd -A1"
    assert_success
    refute_output --partial "camera_properties.iocsh"
}

@test "gen2 defect correction folder is owned by sigray" {
    run bash -c "docker exec andor-gen2 ls -l /opt/epics/synApps/support/areaDetector-master/ADAndor/andorSupport/defect_correction_data"
    assert_output -p "sigray sigray"
    refute_output -p "root"
}

@test "gen2 can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray andor-gen2
}

@test "gen2 logs its screen session to iocData" {
    test_ioc_logs_screen_session_into_folder andor-gen2 $IOC_WORKDIR
}

@test "gen2 synApp module folders files are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray andor-gen2 $IOC_FOLDER
}

@test "gen2 has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port andor-gen2 $EPICS_CA_SERVER_PORT
}

@test "gen2 loaded in camera_properties.db" {
    # Check that geo_mag PV was created
    run docker exec andor-gen2 cat all_pvs.txt
    assert_output -p "geo_mag"
}