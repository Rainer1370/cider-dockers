#!/bin/bash

usage="Usage: $(basename "$0") component desired_timestamp [OPTIONS]
Usage: $(basename "$0") -m

Load all autosave files for a specific machine or for a component with a specific timestamp.
Make sure your component's docker is stopped before running this.

Required arguments:
    component: Folder name of the component you want to reload in iocData
    desired_timestamp: Timestamp or suffix of the autosave files you want to reload

Options:
-h          Display help text and options
-m          Load all autosave files for the current machine
-p=PATH     Overwrite the path to the desired destination folder (defaults to $IOC_DATA/component/autosave)

This script assumes you have IOC_DATA defined in your environment. If the latest .sav file exists, this script will
rename it by appending the current timestamp to it.

This script will load the following autosave files:

- auto_positions
- auto_settings
- built_positions
- built_settings

Example:

    ./scripts/$(basename "$0") -m

    This will grab the autosave values for the current machine (e.g. mx-4123) and copy them to $IOC_DATA.


Example:

    ./scripts/$(basename "$0") apx1 230103-150638

    Assume the current timestamp is 230811-1006313. The following will happen in /opt/epics/iocData/apx1/autosave:

    - Autosave files ending with .sav will be renamed to .sav_230103-150638 (e.g. auto_positions.sav -> auto_positions.sav_230103-150638)
    - Autosave files ending with .sav_230103-150638 will be copied and named .sav (e.g. auto_positions.sav_230103-150638 -> auto_positions.sav)
"

backup_all_autosave() {
    components=$1
    timestamp=$(date +"%y%m%d-%H%M%S")

    echo "Backing up .sav files in $IOC_DATA"
    for component in $components; do
        autosave_folder=$IOC_DATA/$component/autosave
        backup_component_autosave $autosave_folder $timestamp
    done
}

backup_component_autosave() {
    autosave_folder=$1
    timestamp=$2

    for old_filepath in $autosave_folder/*.sav; do
        new_filepath=${old_filepath}_${timestamp}
        print_filename_change $old_filepath $new_filepath

        mv $old_filepath $new_filepath
    done
    echo ""
}

print_filename_change() {
    old_filepath=$1
    new_filepath=$2

    old_filename=$(basename $old_filepath)
    new_filename=$(basename $new_filepath)
    echo "  $old_filename -> $new_filename"
}

load_component_autosave() {
    autosave_folder=$1
    desired_timestamp=$2
    current_timestamp=$(date +"%y%m%d-%H%M%S")

    # Glob should expand to nothing if no files match
    shopt -s nullglob
    source_files=($autosave_folder/*.sav_$desired_timestamp)
    shopt -u nullglob

    if [[ ${#source_files[@]} -eq 0 ]]; then
        echo "No autosave files found with timestamp $desired_timestamp in $autosave_folder"
        exit 1
    fi

    echo "Backing up current .sav files in $autosave_folder"
    backup_component_autosave $autosave_folder $current_timestamp

    echo "Loading autosave files with timestamp $desired_timestamp from $autosave_folder"
    for source_file in "${source_files[@]}"; do
        # Remove the timestamp, changing it from *.sav_TIMESTAMP to *.sav
        new_file="${source_file%_${desired_timestamp}}"
        print_filename_change $source_file $new_file

        cp "$source_file" "$new_file"
    done
}

load_machine_autosave() {
    machine_autosave_folder=$machine_save_folder/autosave
    if [[ ! -d $machine_autosave_folder ]]; then
        echo "$machine_autosave_folder does not exist"
        exit 1
    fi
    
    echo "Reloading autosave files from $machine_autosave_folder"
    components=$(ls $machine_autosave_folder)
    for component in $components; do
        machine_component_autosave_path=$machine_autosave_folder/$component

        local_autosave_path=$IOC_DATA/$component/autosave
        mkdir -p $local_autosave_path

        echo "  $machine_component_autosave_path -> $local_autosave_path"
        cp -r $machine_component_autosave_path/* $local_autosave_path
    done
}

from_current_machine=false
autosave_folder=""

while getopts 'hmp:' flag; do
    case $flag in
    h)
        echo "$usage"
        exit
        ;;
    m)
        from_current_machine=true ;;
    p) autosave_folder=$OPTARG ;;
    esac
done

shift $(($OPTIND - 1))
component=$1
desired_timestamp=$2

if [[ $autosave_folder == "" ]]; then
    echo "Setting autosave folder to default"
    autosave_folder=$IOC_DATA/$component/autosave
fi

PREFIXES=(
    auto_positions.sav
    auto_settings.sav
    built_positions.sav
    built_settings.sav
)

if [[ $from_current_machine == false ]]; then
    components=$component
    load_component_autosave $autosave_folder $desired_timestamp
else
    source scripts/helper_functions.sh

    machine_serial=$(get_machine_serial)
    machine_save_folder=$MACHINE_SETTINGS_FOLDER/$machine_serial/saves
    components=$(ls $machine_save_folder/autosave)
    backup_all_autosave "$components"
    load_machine_autosave
fi