#!/bin/bash
source scripts/helper_functions.sh

MACHINE_ID=$1
SETTINGS_FOLDER=$2

# TODO CS-453: After migration all of this can be forgone as we won't use this config file generated anymore
if [[ $SETTINGS_FOLDER == "" ]]; then
    SETTINGS_FOLDER="settings"
fi
SETTINGS_FILE="$SETTINGS_FOLDER/selected_machine.config"

MACHINE_FILE=$(get_config_file $MACHINE_ID)
DEFAULT_MACHINE_ID="offline-dockers"


# Default to mx-4122
if [[ ! -f $MACHINE_FILE ]]; then
    MACHINE_FILE=$(get_config_file $DEFAULT_MACHINE_ID)
    echo "Machine ID $MACHINE_ID not found. Defaulting to $DEFAULT_MACHINE_ID.config"
fi

# Our system settings should link to the machine's settings file
echo "Linking $SETTINGS_FILE to $MACHINE_FILE"
ln -sfr $MACHINE_FILE $SETTINGS_FILE

# Update the environment
source $CIDER_REPO/settings/environment.sh

# Link to the new machine's settings
$CIDER_REPO/scripts/link_settings.sh $MACHINE_ID