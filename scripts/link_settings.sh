#!/bin/bash
usage="Usage: $(basename "$0")

Link to the current machine's settings. This includes:

    - Runtime files that take effect immediately or after restarting the IOC (e.g. hdf5 xml files)
    - Environment variables
    - The currnet machine compose file
Saves the current machine's settings to CIDER. This includes:
"

link_to_build_files() {
    for component in $(get_components); do
        build_contexts=$(./operate_machine.sh -m $machine_serial config $component | grep context | awk '{print $2}' | uniq)
        build_folder=$selected_settings_folder/build/$component
        mkdir -p $build_folder

        for path in ${build_contexts[@]}; do
            ln -sf $path $build_folder
        done
    done
}

link_to_run_files() {
    # Create a symbolic link to each bind mount and build context
    for component in $(get_components); do
        bind_mounts=$(./operate_machine.sh -m $machine_serial config $component | grep source | grep cider | awk '{print $2}')
        runtime_folder=$selected_settings_folder/runtime/$component

        # Only create folders for components that have bind mounts
        if [[ $bind_mounts != "" ]]; then
            mkdir -p $runtime_folder

            for path in ${bind_mounts[@]}; do
                ln -sf $path $runtime_folder
            done
        fi
    done
}

link_to_extras() {
    # Link to the environment settings
    common_settings_file=$(get_base_environment_file)
    ln -s $common_settings_file $selected_settings_folder/base_environment.config

    config_file=$(get_config_file $machine_serial)
    ln -s $config_file $selected_settings_folder/environment.config

    # Link to the machine compose file
    compose_file=$(get_compose_file $machine_serial)
    ln -s $compose_file $selected_settings_folder/compose.yml

    # Link to the service file
    service_file=$(get_service_file $machine_serial)
    ln -s $service_file $selected_settings_folder/service.sh
}

machine_serial=$1

DEFAULT_MACHINE="offline-dockers"
if [[ $machine_serial == "" ]]; then
    echo "No machine serial specified. Using the default machine: $DEFAULT_MACHINE"
    machine_serial=$DEFAULT_MACHINE
fi

source scripts/helper_functions.sh

selected_settings_folder=$CIDER_REPO/settings/current_machine
echo "Selecting '$machine_serial' in $selected_settings_folder"

mkdir -p $selected_settings_folder

# Remove existing links
if [[ $(ls $selected_settings_folder) != "" ]]; then
    rm -rf $selected_settings_folder/**
fi

link_to_extras
link_to_build_files
link_to_run_files

echo "Created links to the current machine's settings in $selected_settings_folder"