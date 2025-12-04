#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-helpers.bash

setup_file() {
    export GALIL_IOC_FOLDER="/opt/epics/synApps/iocs"
    export TOMOSCAN_IOC_FOLDER="/opt/epics/synApps/support/tomoscan"

    export GALIL_WORKDIR="$GALIL_IOC_FOLDER/pxm1/iocBoot/iocpxm1"
    export TOMOSCAN_WORKDIR="$TOMOSCAN_IOC_FOLDER/iocBoot/iocTomoScan_prisma"

    export EPICS_CA_SERVER_PORT=$(grep PXM1_PORT $BASE_ENV_FILE | awk -F= '{print $2}')
    export EXPECTED_G1=$(printf '50\n50\n50\n50\n')

    start_devices pxm1 all
}

teardown_file() {
    stop_devices pxm1
}

test_container_uses_the_correct_ioc_repo() {
    # Use the correct pxm IOC repo
    run bash -c "docker exec pxm1-$IMAGE_TAG git remote -v"
    assert_output --partial "$IOC_REPO.git"
}

get_files_updated_after_postprocess() {
    list_tomoscan_files_by_time="docker exec pxm1-gen1 ls /opt/epics/synApps/support/tomoscan/tomoscan -lt"
    get_file_modified_after_postprocess="grep -A1 'postprocess_flat_and_dark.py' | tail -1"

    run bash -c "$list_tomoscan_files | $get_file_modified_after_postprocess"
}

# TODO: Find out if we still need to change branches for gen1 and gen2 since branch doesn't exist anymore?
get_motorpigcs2_branch() {
    run bash -c "docker exec pxm1-$IMAGE_TAG bash -c 'cd /opt/epics/synApps/support/motor-master/modules/motorPIGCS2 && git branch'"
}

print_srps_G1_column() {
    VARIATION=$1

    CONTENTS=$(docker exec pxm1-$VARIATION cat /opt/epics/synApps/iocs/pxm1/pxm1App/src/srps.txt)
    G1=$(echo "$CONTENTS" | awk 'NR>1 {print $6}')

    run echo "$G1"
    assert_success
    refute_output ""
}

test_srps_sets_the_correct_motor_pvs_for_anodes() {
    variation=$1
    anode_x=$2
    anode_z=$3

    run docker exec pxm1-gen1 head /opt/epics/synApps/iocs/pxm1/pxm1App/src/srps.st
    assert_output -p "AnodeXPV=$anode_x"
    assert_output -p "AnodeZPV=$anode_z"
}

test_srps_motor_pvs_are_generic() {
    variation=$1
    run docker exec pxm1-$variation head /opt/epics/synApps/iocs/pxm1/pxm1App/src/srps.st
    assert_line 'program srps("P=pxm1:srps:,G=pxm1:GPS1:,AnodeXPV={ANODE_X},AnodeZPV={ANODE_Z}")'

    run docker exec pxm1-$variation cat /opt/epics/synApps/iocs/pxm1/iocBoot/iocpxm1/srps.cmd
    assert_line 'dbLoadRecords("$(TOP)/pxm1App/Db/srps.db","P=pxm1:,R=srps:,G=pxm1:GPS1:,AnodeX=$(ANODE_X),AnodeZ=$(ANODE_Z)")'
}

@test "variations do not share common files" {
    test_variation_folders_do_not_share_common_files pxm1 common gen2
    test_variation_folders_do_not_share_common_files pxm1 common chroma
}

@test "variation folders contains the same files as their submodule" {
    test_variation_folder_contains_the_same_files_as_its_submodule pxm1 common pxm1docker
    test_variation_folder_contains_the_same_files_as_its_submodule pxm1 gen2 pxm1_docker_gen2
    test_variation_folder_contains_the_same_files_as_its_submodule pxm1 gen2 pxm1_docker_manch
}

# TODO: Run test_ioc_is_running separately for each variation?
# bats file_tags=gen1
@test "gen1 IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "gen1 has the correct build arguments" {
    IMAGE_TAG=gen1
    IOC_REPO=pxm1
    test_container_uses_the_correct_ioc_repo IMAGE_TAG IOC_REPO

    # The postprocess file was not replaced, so it should have files that were modified after it
    get_files_updated_after_postprocess
    refute_output ""

    # gen1 IOC does not have a srps file at all
    run docker exec pxm1-$IMAGE_TAG ls /opt/epics/synApps/iocs/pxm1/pxm1App/src
    assert_success
    refute_output ""
    refute_output "srps.txt"
}

@test "gen1 can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray pxm1-gen1
}

@test "gen1 logs its screen session to iocData" {
    test_ioc_logs_screen_session_into_folder pxm1-gen1 $GALIL_WORKDIR
    test_ioc_logs_screen_session_into_folder pxm1-gen1 $TOMOSCAN_WORKDIR
}

@test "gen1 synApp module folders are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray pxm1-gen1 $GALIL_IOC_FOLDER
    test_folder_in_container_is_owned_by_user_sigray pxm1-gen1 $TOMOSCAN_IOC_FOLDER
}

@test "gen1 has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port pxm1-gen1 $EPICS_CA_SERVER_PORT
}

@test "gen1 sets the correct PVs for Anode X and Anode Z" {
    skip "gen1 does not have srps"
    test_srps_sets_the_correct_motor_pvs_for_anodes gen1 DMC01:F DMC01:H
}

@test "gen1 motor PVs are generic" {
    skip "gen1 does not have srps"
    test_srps_motor_pvs_are_generic gen1
}

# bats file_tags=gen2
@test "gen2 IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "gen2 has the correct build arguments" {
    IMAGE_TAG=gen2
    IOC_REPO=pxm1_gen2
    test_container_uses_the_correct_ioc_repo IMAGE_TAG IOC_REPO

    # The postprocess file was replaced, so it should be the last thing modified
    get_files_updated_after_postprocess
    assert_output --partial "postproces"

    # gen2/merck should have a modified srps file
    EXPECTED_G1=$(printf '50\n50\n50\n')
    print_srps_G1_column $IMAGE_TAG
    assert_output "$EXPECTED_G1"
}

@test "gen2 includes a post initialization script for setting PVs that won't hold with autosave" {
    run docker exec pxm1-gen2 bash -c "cat st.cmd"
    assert_output -p "< post.cfg"
}

@test "gen2 does not autosave the source arm brake PV's value because it should always initialize as Off to prevent crashes" {
    run bash -c "cat $IOC_DATA/pxm1/autosave/auto_settings.sav | grep DMC02:Galil0Bo10"

    # Value is not saved
    refute_output -p "DMC02:Galil0Bo10_CMD.VAL"

    # Description is saved
    assert_output -p "DMC02:Galil0Bo10_CMD.DESC"

    # Value is set to Off
    run caget -t DMC02:Galil0Bo10_CMD.VAL
    assert_output Off
}

@test "gen2 does not autosave the wedge brake PV's value because it should always initialize as Off to prevent crashes" {
    run bash -c "cat $IOC_DATA/pxm1/autosave/auto_settings.sav | grep DMC02:Galil0Bo11"

    # Value is not saved
    refute_output -p "DMC02:Galil0Bo11.VAL"

    # Description is saved
    assert_output -p "DMC02:Galil0Bo11.DESC"

    # Value is set to Off
    run caget -t DMC02:Galil0Bo11.VAL
    assert_output Off
}

@test "gen2 can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray pxm1-gen2
}

@test "gen2 logs its screen session to iocData" {
    test_ioc_logs_screen_session_into_folder pxm1-gen2 $GALIL_WORKDIR
    test_ioc_logs_screen_session_into_folder pxm1-gen2 $TOMOSCAN_WORKDIR
}

@test "gen2 synApp module folders are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray pxm1-gen2 $GALIL_IOC_FOLDER
    test_folder_in_container_is_owned_by_user_sigray pxm1-gen2 $TOMOSCAN_IOC_FOLDER
}

@test "gen2 has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port pxm1-gen2 $EPICS_CA_SERVER_PORT
}

@test "gen2 sets the correct PVs for Anode X and Anode Z" {
    test_srps_sets_the_correct_motor_pvs_for_anodes gen2 DMC01:F DMC01:H
}

@test "gen2 motor PVs are generic" {
    test_srps_motor_pvs_are_generic gen2
}

# bats file_tags=manch
@test "manch IOC is running" {
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "manch has the correct build arguments" {
    IMAGE_TAG=manch
    IOC_REPO=pxm1_manch
    test_container_uses_the_correct_ioc_repo IMAGE_TAG IOC_REPO

    # The postprocess file was replaced, so it should be the last thing modified
    get_files_updated_after_postprocess
    assert_output --partial "postproces"

    # manch should not have a modified srps file
    print_srps_G1_column $IMAGE_TAG
    refute_output "$EXPECTED_G1"
}

@test "manch can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray pxm1-manch
}

@test "manch logs its screen session to iocData" {
    test_ioc_logs_screen_session_into_folder pxm1-manch $GALIL_WORKDIR
    test_ioc_logs_screen_session_into_folder pxm1-manch $TOMOSCAN_WORKDIR
}

@test "manch synApp module folders are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray pxm1-manch $GALIL_IOC_FOLDER
    test_folder_in_container_is_owned_by_user_sigray pxm1-manch $TOMOSCAN_IOC_FOLDER
}

@test "manch has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port pxm1-manch $EPICS_CA_SERVER_PORT
}

@test "manch motor PVs are generic" {
    test_srps_motor_pvs_are_generic manch
}

# bats file_tags=chroma
@test "chroma has the correct build arguments" {
    IMAGE_TAG=chroma
    IOC_REPO=pxm1_chroma
    test_container_uses_the_correct_ioc_repo IMAGE_TAG IOC_REPO

    # The postprocess file was not replaced, so it should have files that were modified after it
    get_files_updated_after_postprocess
    refute_output ""

    # gen1 IOC does not have a srps file at all
    # run docker exec pxm1-$IMAGE_TAG ls /opt/epics/synApps/iocs/pxm1/pxm1App/src
    # assert_success
    # refute_output ""
    # refute_output "srps.txt"

    # Chroma does not have these PVs: DMC03, DMC04, and meer3
    ALL_PVS=$(docker exec pxm1-$IMAGE_TAG bash -c "cat /opt/epics/synApps/iocs/pxm1/iocBoot/iocpxm1/dbl-all.txt")
    run bash -c 'echo "$ALL_PVS" | grep DMC03'
    assert_output ""

    run bash -c 'echo "$ALL_PVS" | grep DMC04'
    assert_output ""

    run bash -c 'echo "$ALL_PVS" | grep meer3'
    assert_output ""
}

@test "chroma can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray pxm1-manch
}

@test "chroma logs its screen session to iocData" {
    test_ioc_logs_screen_session_into_folder pxm1-manch $GALIL_WORKDIR
    test_ioc_logs_screen_session_into_folder pxm1-manch $TOMOSCAN_WORKDIR
}

@test "chroma synApp module folders are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray pxm1-manch $GALIL_IOC_FOLDER
    test_folder_in_container_is_owned_by_user_sigray pxm1-manch $TOMOSCAN_IOC_FOLDER
}

@test "chroma has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port pxm1-manch $EPICS_CA_SERVER_PORT
}

@test "chroma motor PVs are generic" {
    test_srps_motor_pvs_are_generic chroma
}

# TODO: Use the correct ports for merck stage's pxm1 and mcs2
# bats file_tags=merck-stage
@test "merck-stage IOCs is running" {
    # CONTAINER_NAME=pxm1-merck-stage
    # IOC=pxm1
    test_ioc_is_running $EPICS_CA_SERVER_PORT

    # IOC=mcs2
    test_ioc_is_running $EPICS_CA_SERVER_PORT
}

@test "merck-stage logs its screen session" {
    test_ioc_logs_screen_session_into_folder pxm1-merck-stage $GALIL_WORKDIR
    test_ioc_logs_screen_session_into_folder pxm1-merck-stage $TOMOSCAN_WORKDIR
    test_ioc_logs_screen_session_into_folder pxm1-merck-stage /opt/epics/synApps/iocs/mcs2/iocBoot/ioc-mx-mcs2
}

@test "merck-stage synApp module folders are owned by user sigray" {
    test_folder_in_container_is_owned_by_user_sigray pxm1-gen1 $GALIL_IOC_FOLDER
}

@test "merck-stage has the correct EPICS_CA_SERVER_PORT" {
    test_container_has_the_correct_port pxm1-gen1 $EPICS_CA_SERVER_PORT
}

@test "merck-stage can write to autosave folder as user sigray" {
    test_container_can_write_to_autosave_folder_as_user_sigray pxm1-merck-stage
}

@test "merck-stage motor PVs are generic" {
    test_srps_motor_pvs_are_generic merck-stage
}
