#!/bin/bash

: <<'END'
This is a convenience script for performing docker compose commands on devices.
This script servicse two purposes:

    - Makes it easier to start a specific service from the root of the repo
    - Ensures device compose files have access to the Docker_env.list environment variables

INPUTS:

    - Device folder name
    - Service name
        - If this is set to "all", it will start all services defined in that device's compose file
        - If this is set to "down", it will bring down all services defined in that devices' compose file
    - Docker compose command

To use the scrpt, do the following in a terminal from the root directory of the repo:

    ./operate_device.sh <device folder name> <service name> <docker compose command>

This is equivalent to running the following in the device folder name:

    docker-compose --env-file ../settings/Docker_env.list <service name> <docker compose command>

EXAMPLES:

Start all shadobox services:

    ./operate_device.sh shadobox all up -d


Start shadobox-manch service:

    ./operate_device.sh shadobox shadobox-manch up -d


Stop the shadobox-manch service (or any services defined in the shadobox compose file)

    ./operate_device.sh shadobox down


View the evaluated configuration for shadobox-manch:

    ./operate_device.sh shadobox shadobox-manch config

To run in test mode (using Docker_env_test.list instead of Docker_env.list)

    ./operate_machine.sh test up -d

END

source scripts/helper_functions.sh

# BASE_MACHINE="compose.base-machine.yml"
ENV_FILE=$(get_base_environment_file)
SETTINGS_FILE="settings/current_machine/environment.config"

# Create the settings file if it doesn't exist
if [[ ! -f $SETTINGS_FILE ]]; then
    echo "Settings file $SETTINGS_FILE does not exist. Creating one and linking it to the default."
    ./scripts/select_settings.sh
fi

# Check for optional flags
while getopts 't' flag; do
    case $flag in
        t) ENV_FILE="settings/Docker_env_test.list"
    esac
done

# Remove the optional arguments from the input and get the rest of the arguments
shift $(( $OPTIND - 1 ))

DEVICE=$1
SERVICE=$2

# Get the rest of the commands
shift 2
COMMAND=$@

if [[ $SERVICE == "all" ]]; then
    # If user wants to start all versions of a device, we need to set service to blank
    SERVICE=""
elif [[ $SERVICE == "down" ]]; then
    # If user wants to bring it all versions of that device down, then we don't need to specify a service
    COMMAND=$SERVICE
    SERVICE=""
fi

# Export variables from our files into this environment so compose can use variable substitution
set -a
source $ENV_FILE
source $SETTINGS_FILE
set +a

# Move into the device container and execute the command with the latest version tag for image tagging
FULL_COMMAND="
    docker compose -f components/$DEVICE/compose.yml $COMMAND $SERVICE
"
echo $FULL_COMMAND
eval $FULL_COMMAND