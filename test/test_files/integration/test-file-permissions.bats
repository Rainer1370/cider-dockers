#!/usr/bin/env bats

# Can't figure out how to load this in setup_suite or setup_file
# It only seems to load the asserts helpers if I do this globally or in setup()
load $PROJECT_ROOT/test/test_helper/bats-support/load
load $PROJECT_ROOT/test/test_helper/bats-assert/load
load $PROJECT_ROOT/test/test_helper/common-hardware-helpers.bash

# bats file_tags=hardware

setup_file() {
    source $CIDER_REPO/settings/environment.sh

    # Get the /data or /data1 folder name, since the name is dependent on the system
    export DATA_FOLDER=$(lsblk | grep data | awk '{print $NF}')
    
    # AttoMap does not mount a data drive and uses /data linked to /home/linuxshare
    if [[ -z $DATA_FOLDER ]]; then
        export DATA_FOLDER=/data
    fi
    
    export MDA_FOLDER=$(ls $DATA_FOLDER | grep -i mda)
    export F_DRIVE=/media/f
}

@test "devices iocData is owned by user sigray" {
    # Make sure no files are owned by user root
    run bash -c "ls -l -R $IOC_DATA | grep root"
    assert_output ""

    # Total number of contents (files and folders) in data folder should match contents owned by sigray
    num_ioc_folder_contents=$(find $IOC_DATA -printf '%u %g %p\n' | wc -l)
    num_contents_owned_by_sigray=$(find $IOC_DATA -group sigray -user sigray | wc -l)
    assert_equal $num_ioc_folder_contents $num_contents_owned_by_sigray
}

@test "data drive in mounted onto data1" {
    # Check drive is mounted
    run bash -c "lsblk"
    assert_output -p "7.3T"

    # Check drive has been partitioned and mounted onto data1
    run bash -c "lsblk"
    assert_output -p "/data1"
}

@test "data folder does not link to itself" {
    run ls $DATA_FOLDER
    refute_output -p $DATA_FOLDER
}

# TODO: Add test that checks that user can read from USB devices that are in use (or udev rules include group sigray)

@test "data folder allows sigray to read and write to it" {
    run ls -ld $DATA_FOLDER
    assert_output -p "sigray sigray"
    refute_output "root"
}

@test "pxm1/apx1/xrf1 save data folder for scan records (mda folder) allows write permissions" {
    # Check the mda folder exists
    run ls $DATA_FOLDER
    assert_output -p $MDA_FOLDER

    # Check the mda folder has the correct permissions
    for folder in $MDA_FOLDER; do
        run ls -ld $DATA_FOLDER/$folder
        assert_output --regexp "^.rw.rw.r"
    done
}

@test "Windows f drive in mounted" {
    # Check drive is mounted
    run bash -c "cat /etc/fstab"
    assert_output -p "//10.0.0.21/f"
}

@test "Windows f folder allows sigray to read and write to it" {
    run ls -ld $f_drive
    assert_output -p "sigray sigray"
    refute_output "root"
}

@test "Local environment variables are synced CIDER settings" {
    # bashrc sources the files
    run bash -c "cat ~/.bashrc"
    assert_output -p "source $CIDER_REPO/settings/environment.sh"

    # Check that the bashrc address list matches the settings file's address list
    BASHRC_SETTINGS=$EPICS_CA_ADDR_LIST

    source $SETTINGS_FILE
    DOCKER_SETTINGS=$EPICS_CA_ADDR_LIST

    assert_not_equal "" "$BASHRC_SETTINGS"
    assert_equal "$BASHRC_SETTINGS" "$DOCKER_SETTINGS"
}

@test "desktop shortcuts were generated and are valid" {
    ALL_APPLICATIONS=$(./operate_machine.sh config | grep container | awk -F: '{print $2}' | grep -v base | grep -v epic | grep -v sigray_iocs)
    ALL_APPLICATIONS=$(printf "$ALL_APPLICATIONS\nportainer")

    LOCAL_APPLICATIONS=~/.local/share/applications

    # All the shortcuts were generated
    NUM_CONTAINERS=$(echo "$ALL_APPLICATIONS" | wc -l)
    NUM_APPLICATIONS=$(ls $LOCAL_APPLICATIONS | wc -l)
    assert_equal 1 $(($NUM_APPLICATIONS >= $NUM_CONTAINERS))

    # Each shortcut is valid
    for shortcut in $ALL_APPLICATIONS; do
        APP=${shortcut^}.desktop
        SHORTCUT_PATH="$LOCAL_APPLICATIONS/$APP"

        run ls $LOCAL_APPLICATIONS
        assert_output -p $APP

        run desktop-file-validate $SHORTCUT_PATH
        assert_output ""
    done
}

@test "all meers have symbolic links to their USB" {
    NUM_MEER=$(cat /etc/udev/rules.d/meerstetter.rules | grep meer | wc -l)
    NUM_LINKS=$(ls -l /dev | grep meer | wc -l)
    assert_equal $NUM_MEER $NUM_LINKS
}

@test "Sigray UID and GID in dockers match those on the local system" {
    run id -u sigray
    assert_output $SIGRAY_GID
}

@test "All selected settings link to valid files and folders" {
    # Source: https://stackoverflow.com/questions/8049132/how-can-i-detect-whether-a-symlink-is-broken-in-bash
    get_invalid_links="find settings/current_machine -type l ! -exec test -e {} \; -print"
    invalid_links=$(eval $get_invalid_links)
    echo $invalid_links

    if [[ $invalid_links != "" ]]; then
        get_actual_path_from_links="$get_invalid_links | xargs readlink"
        get_actual_paths_and_ignore_all_adl="$get_actual_path_from_links | grep -v all_adl"
        run eval $get_actual_paths_and_ignore_all_adl
        assert_output ""
    fi
}

@test "The machine's system service script exists" {
    machine_service_script="settings/machines/$MACHINE_SERIAL/service.sh"
    run ls $machine_service_script
    assert_output $machine_service_script
}

@test "samba is enabled and running with /data1" {
    # samba is enabled
    run bash -c "systemctl list-unit-files --state=enabled | grep smb"
    refute_output ""

    # samba is running
    run systemctl is-active smb.service
    assert_output active

    # samba is connected to the data drive
    samba_conf=$(cat /etc/samba/smb.conf)

    # the samba config has 3 instances of data1: in the title [data1], the comment, and the path /data1
    data_folder_name=$(echo $DATA_FOLDER | tr -d "/")
    run bash -c "cat /etc/samba/smb.conf | grep $data_folder_name | wc -l"
    assert_output 3
}