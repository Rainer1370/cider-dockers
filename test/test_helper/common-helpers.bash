#!/usr/bin/env bash

declare -g -A CONFIG_TO_MACHINE_ID=(
    ["gen1"]=mx-4122
    ["gen2"]=mx-4123
    ["apex"]=ax-1519
    ["attomap"]=am-1131
)

start_devices() {
    DEVICE=$1
    SERVICE=$2
    CONFIG=$3

    # Default to gen1 if no config is passed in
    if [[ -z $CONFIG ]]; then
        CONFIG=gen1
    fi

    # All configs should be defined
    MACHINE_ID=${CONFIG_TO_MACHINE_ID[$CONFIG]}
    run echo $MACHINE_ID
    refute_output ""

    run ./scripts/select_settings.sh $MACHINE_ID
    refute_output -p "not found"
    assert_output -p $MACHINE_ID

    # Must build the base image first if it exist
    if [[ $(./operate_device.sh -t $DEVICE all config | grep container_name | grep $DEVICE-base) != "" ]]; then
        ./operate_device.sh -t $DEVICE $DEVICE-base build
    fi
    
    ./operate_device.sh -t $DEVICE $SERVICE up -d --build
}

stop_devices() {
    DEVICE=$1
    ./operate_device.sh -t $DEVICE down
}

test_ioc_is_running() {
    # Check that the IOC is running in a telnet session
    TELNET_PORT=$1
    echo -e '\x1dclose\x0d' | telnet localhost $TELNET_PORT
    run echo $?
    assert_output 0
}

test_docker_screen_session_is_running() {
    container_name=$1
    screen_name=$2
    run docker exec $container_name screen -ls

    # Ensure there is a running, non-dead IOC
    assert_output -p $screen_name
    assert_output -p "(Detached)"
}

test_window_is_open() {
    CONTAINER_NAME=$1
    WINDOW_NAME=$2

    run bash -c "docker exec $CONTAINER_NAME wmctrl -lx | grep '$WINDOW_NAME'"
    assert_success
    refute_output ""
}

test_container_can_write_to_autosave_folder_as_user_sigray() {
    CONTAINER=$1

    test_user_is_sigray $CONTAINER
    test_container_autosave_folder_is_owned_by_user_sigray $CONTAINER
    test_ioc_can_write_to_autosave $CONTAINER
}

test_user_is_sigray() {
    CONTAINER=$1
    run docker exec $CONTAINER whoami
    assert_output "sigray"

    # Check that its UID and GID is correct
    run docker exec $CONTAINER id -u sigray
    assert_output $SIGRAY_GID

    run docker exec $CONTAINER id -g sigray
    assert_output $SIGRAY_GID
}

test_container_autosave_folder_is_owned_by_user_sigray() {
    CONTAINER=$1

    # Check container's autosave folder is also owned by sigray
    run docker exec $CONTAINER bash -c "ls -l | grep autosave"
    assert_output -p "sigray sigray"
}

test_ioc_can_write_to_autosave() {
    CONTAINER=$1

    # Need to check for recent updates because user may already have autosave files from previous successful runs
    # Check the file exists
    last_updated_file=$(docker exec $CONTAINER ls -rt autosave | tail -n 1)
    run echo $last_updated_file
    assert_success
    refute_output ""

    # Autosave file should not be empty
    run docker exec $CONTAINER cat "autosave/${last_updated_file}"
    assert_success
    refute_output ""

    # Check the latest file was updated in the last 24 hours
    current_time=$(date +%s)
    latest_update_time=$(docker exec $CONTAINER stat "autosave/$last_updated_file" -c %Y)
    time_difference=$(($current_time - $latest_update_time))

    autosave_updated_recently=$(($time_difference < 86400))
    assert_equal 1 $autosave_updated_recently
}

test_ioc_logs_screen_session_into_folder() {
    CONTAINER=$1
    IOC_FOLDER=$2

    current_date=$(date +%Y-%m-%d)
    log_file=$current_date.log

    run docker exec $CONTAINER ls $IOC_FOLDER/iocInfo
    assert_output -p $log_file
}

test_folder_in_container_is_owned_by_user_sigray() {
    CONTAINER=$1
    IOC_FOLDER=$2

    # None of the contents are owned by root
    run docker exec $CONTAINER bash -c "ls -l -R $IOC_FOLDER | grep root"
    assert_output ""

    # All contents are owned by sigray
    num_ioc_folder_contents=$(docker exec $CONTAINER find $IOC_FOLDER -printf '%u %g %p\n' | wc -l)
    num_contents_owned_by_sigray=$(docker exec $CONTAINER find $IOC_FOLDER -group sigray -user sigray | wc -l)
    assert_equal $num_ioc_folder_contents $num_contents_owned_by_sigray
}

test_container_has_the_correct_port() {
    CONTAINER=$1
    EPICS_CA_SERVER_PORT=$2

    # Make sure the port is defined and not empty (and remove quotes)
    PORT=$(docker inspect $CONTAINER | grep EPICS_CA_SERVER_PORT | awk -F= '{print $2}')    
    TRIMMED_PORT=$(echo $PORT | tr -d '"')
    run echo $TRIMMED_PORT
    assert_output --regexp "[0-9]+"
    assert_output $EPICS_CA_SERVER_PORT
}

test_machine_has_no_duplicate_ports() {
    MACHINE=$1
    DEVICES=$(./operate_machine.sh -m $MACHINE config | grep container_name | awk -F: '{print $2}')
    
    # Count the number of duplicate ports
    DUPLICATE_PORTS=$(./operate_machine.sh -m $MACHINE config | grep EPICS_CA_SERVER_PORT | sort | uniq --count --repeated)
    assert_equal $DUPLICATE_PORTS ""
}

test_variation_folders_do_not_share_common_files() {
    COMPONENT=$1
    shift
    VARIATIONS=$@

    COMPONENT_PATH=components/$COMPONENT

    for VARIATION in $VARIATIONS; do
        for SECOND_VARIATION in $VARIATIONS; do
            if [[ $VARIATION != $SECOND_VARIATION ]]; then

                run diff --brief --new-file --report-identical-files $COMPONENT_PATH/$VARIATION $COMPONENT_PATH/$SECOND_VARIATION
                assert_output -p "differ"
                refute_output -p "identical"
            fi
        done
    done
}

test_all_variation_folders_do_not_share_common_files() {
    component=$1

    all_variations=$(find components/$component -maxdepth 1 -type d | cut -d/ -f3- | grep -v submodules)
    test_variation_folders_do_not_share_common_files "$all_variations"
}

test_variation_folder_contains_the_same_files_as_its_submodule() {
    COMPONENT=$1
    VARIATION=$2
    SUBMODULE=$3

    COMMON_FOLDER=components/$COMPONENT/common
    VARIATION_FOLDER=components/$COMPONENT/$VARIATION
    SUBMODULE_FOLDER=components/$COMPONENT/submodules/$SUBMODULE

    # We expect some files to differ because we made fixes or updates
    IGNORED_PATTERNS=(
        # All containers
        common/assemble_synApps.sh
        # pxm1
        common/start_tomoscan_prisma.py
        gen2/srps.txt
        # shadobox
        common/DALSA
        # medm/apex
        # TODO: check if we should update the apex medm submodule with the common files.
        submodules/medm_apex150_docker/all_adl/Teledyne.adl
        submodules/medm_apex150_docker/all_adl/motor8x.adl
        submodules/medm_apex150_docker/all_adl/Laminography.adl
        # use common if xrm2 ioc doesn't exist or srps isn't used
        submodules/medm_apex150_docker/all_adl/srps.adl
        submodules/medm_apex150_docker/all_adl/gamma_black.adl
        # medm/apex-1519
        submodules/ax-1519/all_adl/srps.adl
        submodules/ax-1519/all_adl/Teledyne.adl
        submodules/ax-1519/all_adl/motor8x.adl
        submodules/ax-1519/all_adl/gamma_black.adl
        submodules/ax-1519/all_adl/Laminography.adl
        # medm/gen1
        gen1/all_adl/Prisma.adl
        gen1/start_medm_screens.sh
        submodules/medm_docker_prisma_gen1/all_adl/srps.adl
        submodules/medm_docker_prisma_gen1/all_adl/gamma_black.adl
        submodules/medm_docker_prisma_gen1/all_adl/dage.adl
        # medm/gen2
        gen2/start_medm_screens.sh
        gen2/all_adl/Prisma.adl
        submodules/medmdocker/all_adl/srps.adl
        submodules/medmdocker/all_adl/gamma_black.adl
        submodules/medmdocker/all_adl/dage.adl
        # shadobox/gen2
        submodules/shadobox_pxrm_gen2/Shadobox_XRM_Attributes.xml
        submodules/shadobox_pxrm_gen2/Shadobox_XRM_Structure.xml
        submodules/shadobox_pxrm_gen2/camera_properties.db
    )
    IGNORE_COMMAND=""
    for PATTERN in "${IGNORED_PATTERNS[@]}"; do 
        IGNORE_COMMAND="$IGNORE_COMMAND | grep -v $PATTERN "
    done

    # No files should differ and ignore files missing from the variation folder since it's a subset of the submodule

    # Had to put this in a command for various reasons:
    #   - diff output does not seem to be able to be stored in a variable using $()
    #   - bats test harness has issues with pipes; 
    #       if the command has a pipe, it needs to do run bash -c <command instead of just run <command>
    #   - Using run bash -c is an issue because IGNORE_COMMAND contains strings, so we need to use quotes to output its full result
    #       So the full command would look like run bash -c "diff ... "$IGNORE_COMMAND""", which fails
    if [[ $VARIATION != "common" ]]; then
        run bash -c "diff --brief --recursive $VARIATION_FOLDER $SUBMODULE_FOLDER $IGNORE_COMMAND"

        # Alternative to assert_success since diff returns exist code 1 instead of 0 if it found differences
        assert_success
        assert_output -p "Only in"

        refute_output -p "differ"
    fi

    # Now check that the common folder has the same items as the submodules
    COMMAND="diff --brief --recursive $COMMON_FOLDER $SUBMODULE_FOLDER $IGNORE_COMMAND"
    run eval "$COMMAND"
    # run echo "$COMMAND"

    # Check success and double check that command actually works since there will always be extra files in the submodule
    assert_success
    assert_output -p "Only in "

    # Ensure all expected files are identical
    refute_output -p "differ"
}

test_machine_is_using_the_correct_shadobox_defect_files() {
    # Check that the machine is using the correct serial number
    expected_serial_number=$1
    assert_equal $expected_serial_number $SBOX_SN 

    # Check that it's on the correct branch
    defect_folder="/opt/epics/synApps/support/areaDetector-master/ADTeledyne/teledyneSupport/defect_correction_data/shadobox_config_files"
    run docker exec shadobox git --git-dir $defect_folder/.git rev-parse --abbrev-ref HEAD
    assert_output $SBOX_SN

    # Check the files have been formatted
    run bash -c "docker exec shadobox ls $defect_folder"
    assert_output -p ${SBOX_SN}_Pixel_Map.json
    assert_output -p ${SBOX_SN}_Pixel_Map_ID.json
}

get_container_start_time() {
    container_name=$1
    # Get the time the container started in seconds
    echo $(docker inspect --format='{{.State.StartedAt}}' $container_name | xargs -n1 date +%s -d)
}

test_container_started_after_motion() {
    container_name=$1
    motion_container=$2

    motion_creation_time=$(get_container_start_time $motion_container)
    container_creation_time=$(get_container_start_time $container_name)

    # This returns 1 if true and 0 if false
    did_motion_start_first=$(($motion_creation_time < $container_creation_time))

    assert_equal $did_motion_start_first 1
}

test_detectors_have_the_correct_camera_properties() {
    SERVICES=$(./operate_machine.sh config --services)
    if [[ $(echo $SERVICES | grep shadobox) != "" ]]; then
        run bash -c "./operate_machine.sh config shadobox | grep MTR"
        assert_line -p "SRC_SAM_MTR: $SRC_SAM_MTR"
        assert_line -p "SAM_DET_MTR: $SAM_DET_MTR"
    fi

    if [[ $(echo $SERVICES | grep andor) != "" ]]; then
        run ./operate_machine.sh config andor
        assert_line -p "ANDOR_Z: $ANDOR_Z"
        assert_line -p "FOCUS_X: $FOCUS_X"
    fi
}

test_machine_mounts_the_correct_medm_variation_folder() {
    variation=$1

    # Check the variation folder is correct
    run echo $MEDM_VARIATION
    assert_output $variation

    variation_path=$CIDER_REPO/components/medm/$MEDM_VARIATION

    # Check config defines the correct paths for the bind mount
    run bash -c "./operate_machine.sh config medm | grep $variation_path"
    assert_output -p "all_adl"
    assert_output -p "start_medm_screens.sh"

    # Check the correct files are actually mounted
    run docker exec medm ls /opt/epics
    assert_output -p start_medm_screens.sh

    for file in $(ls $variation_path/all_adl); do
        run diff $variation_path/all_adl/$file <(docker exec medm cat /opt/epics/all_adl/$file)
        assert_output ""
    done
}