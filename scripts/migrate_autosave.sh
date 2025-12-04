#!/bin/bash
usage="Usage: $(basename "$0") [OPTIONS]
Migrate autosave files from the pre-CIDER location to the new IOC_DATA location.
By default, the path of the old dockers is expected to be in /opt/docker

Options:
-h: Display help text and options
-p: Specify a different path for the parent folder of the the old dockers
"
find_old_autosave_folder() {
    container=$1

    old_autosave_folder=$(find $OLD_FOLDER -maxdepth 2 -type d -wholename "*$container*/autosave" | head -1)
    if [[ -d $old_autosave_folder ]]; then
        if [[ $container == manta-safety ]]; then
            old_autosave_folder=$(find $OLD_FOLDER -maxdepth 2 -type d -wholename "*manta_safety*/autosave" | head -1)
        fi
    fi
    echo $old_autosave_folder
}

copy_autosave_folder() {
    old_autosave_folder=$1
    new_folder=$2

    if [[ $new_folder == "" ]]; then
        echo "ERROR: No path to new folder"
        exit 1
    fi

    if [[ ! -d $old_autosave_folder || $old_autosave_folder == "" ]]; then
        echo "  Skipping $old_autosave_folder because it does not exist"
    else
        if [[ -d $new_folder/autosave ]]; then
            timestamp=$(date +"%y%m%d-%H%M%S")
            echo "  New autosave folder already exists! Moving it to archived_autosave folder with timestamp"
            mv $new_folder/autosave $new_folder/autosave_$timestamp
        else
            mkdir -p $new_folder/autosave
        fi

        echo "  $old_autosave_folder -> $new_folder/autosave"
        mkdir -p $new_folder/autosave
        cp $old_autosave_folder/*.sav $new_folder/autosave
    fi

    echo ""
}

OLD_FOLDER=/opt/docker
while getopts 'hp:' flag; do
    case $flag in
    h)
        echo "$usage"
        exit
        ;;
    p) OLD_FOLDER=$OPTARG ;;
    esac
done

if [[ -d $OLD_FOLDER ]]; then
    OLD_FOLDER=/opt/Docker_Docs
fi

ls $OLD_FOLDER
if [[ $? != 0 ]]; then
    echo "Error: $OLD_FOLDER does not exist!"
    exit 1
fi

# Search for "container_name" in the compose file and only retrieve the name itself
all_containers=$(./operate_machine.sh config --services 2>/dev/null | grep -v base | grep -v epics)

if [[ $all_containers == "" ]]; then
    echo "Could not get all containers"
    exit 1
fi

echo "Creating data folder"
mkdir -p $IOC_DATA

echo "Moving data from their old paths to their new paths"

for container in $all_containers; do
    echo "  Creating a log folder for $container"
    mkdir -p $IOC_DATA/$container/iocInfo

    old_folder=$(find_old_autosave_folder $container)
    new_folder="$IOC_DATA/$container"

    echo "  Copying autosave from $old_folder"
    copy_autosave_folder "$old_folder" "$new_folder"

    if [[ $container == "pxm1" ]]; then
        echo "  Copying tomoscan data to $new_folder"
        old_autosave_folder=$(find $old_autosave_folder/.. -type d -name "autosave_tomoscan")
        new_folder="$IOC_DATA/tomoscan"

        copy_autosave_folder "$old_autosave_folder" "$new_folder"

        echo "  Creating a log folder for tomoscan"
        mkdir -p $new_folder/iocInfo
    fi

    # Copy shadobox log data
    if [[ $container == "shadobox" ]]; then
        echo "  Make the IOC's custom log folder"
        mkdir -p $new_folder/log

        echo "  Copying the log folder for shadobox"

        old_log_folder=$(find /opt/docker -maxdepth 2 -type d -wholename "*$container*/log")

        echo "  $old_log_folder -> $new_folder/log"

        cp -r $old_log_folder $new_folder
        mv $new_folder/log $new_folder/iocInfo
    fi
done

echo "Changing ownership of data folder from root to sigray"
sudo chown -R sigray:sigray $IOC_DATA