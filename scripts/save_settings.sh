#!/bin/bash
usage="Usage: $(basename "$0")

Saves the current machine's settings to CIDER. This includes:

    - Autosave files
    - Network configuration
"

save_network_configuration() {
    echo "Saving network configuration to $machine_save_folder"
    mkdir -p $machine_save_folder
    echo "$(ip address)" > $machine_save_folder/ip_address.txt
}

save_usb_configuration() {
    usb_folder="$machine_save_folder/usb"
    echo "Saving USB configuration to $usb_folder"    
    mkdir -p $usb_folder
    cp /etc/udev/rules.d/* $usb_folder
}

save_os_version() {
    echo "Saving OS version to $machine_save_folder"
    cat /etc/os-release > $machine_save_folder/os-release
}

source scripts/helper_functions.sh

machine_serial=$(get_machine_serial)
machine_save_folder=$MACHINE_SETTINGS_FOLDER/$MACHINE_SERIAL/saves

save_network_configuration
save_usb_configuration
./scripts/save_autosave.sh
save_os_version
