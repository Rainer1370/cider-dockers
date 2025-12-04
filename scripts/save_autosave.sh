#!/bin/bash
usage="Usage: $(basename "$0")

Saves the current machine's autosave files to CIDER. This also strips the date from the file.
"

while getopts 'h' flag; do
    case $flag in
    h)
        echo "$usage"
        exit
        ;;
    esac
done

save_autosave() {
    autosave_folders=$1
    destination_parent_folder=$2
    suffix=$3

    echo "Copying autosave files to CIDER and IOC_DATA with suffix: $suffix"
    for source_folder in $autosave_folders; do
        if [ ! -d $source_folder ]; then
            echo "Autosave source_folder: '$source_folder' doesn't exist"
            continue
        fi

        # Get the component from the parent source_folder of the autosave path
        component=$(echo $source_folder | awk -F/ '{print $(NF-1)}')
        destination_folder=${destination_parent_folder}/${component}
        docker_destination_folder=${IOC_DATA}/${component}/autosave

        save_component_autosave_locally $source_folder $destination_folder
        save_component_autosave_in_docker $source_folder $docker_destination_folder $suffix

    done
}

save_component_autosave_locally() {
    source_folder=$1
    destination_folder=$2

    echo "  $source_folder -> $destination_folder"

    # Copy the .sav files to the component's source_folder
    mkdir -p $destination_folder
    cp $source_folder/*.sav $destination_folder

    # Remove the first line with the date, so we only track value changes
    sed -i '1d' $destination_folder/*.sav
}

save_component_autosave_in_docker() {
    # This doesn't actually save it to the docker; instead it saves it to its IOC_DATA bind mount
    # with a suffix (mimicking timestamps).
    source_folder=$1
    destination_folder=$2
    suffix=$3

    # Loop through each file and copy it with the suffix
    for file in $source_folder/*.sav; do
        filename=$(basename $file)
        new_filename=${filename}_${suffix}
        cp "$file" "$destination_folder/$new_filename"
    done
}

pushd $CIDER_REPO

source scripts/helper_functions.sh

AUTOSAVE_FOLDERS=$(./operate_machine.sh config | grep autosave | grep source | awk '{print $2}')
MACHINE_SERIAL=$(get_machine_serial)
SELECTED_CONFIG_FILE=$(get_selected_settings_config)
MACHINE_AUTOSAVE_FOLDER=$MACHINE_SETTINGS_FOLDER/$MACHINE_SERIAL/saves/autosave

save_autosave "$AUTOSAVE_FOLDERS" "$MACHINE_AUTOSAVE_FOLDER" $CHECKPOINT_NAME

popd