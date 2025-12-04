#!/bin/bash
usage="Usage: $(basename "$0") [COMPOSE_FLAGS] COMMAND [OPTIONS]

Wrapper for running docker compose commands on the selected machine.

COMPOSE_FLAGS:
    -p=PROFILE: Specify the docker compose profile you want to use

COMMAND: Any docker compose command (e.g. up, stop, restart)

OPTIONS:
    -h:         Display help text and options
    -m=MACHINE: Change the machine to operate on
    -t:         Run in test mode (with test paths)

This script ensures the machine's environment variables are set correctly 
and includes the base machine components and base components.

Example: $(basename "$0") up -d
Example: $(basename "$0") -m base-components build medm
Example: $(basename "$0") -p tools config
"

remove_conflicting_containers() {
    # Remove any conflicting container names to avoid "container already exists" error
    # Put names onto sorted new lines so we can use comm to find the intersecting containers
    deprecated_container_names=$(docker ps -a --format "{{.Image}} {{.Names}}" | grep epics | awk '{print $2}' | sort -u)
    conflicting_container_names=$(comm -12 <(echo "$deprecated_container_names") <(echo "$CONTAINERS_TO_RUN"))

    if [[ $conflicting_container_names ]]; then
        docker rm -f $conflicting_container_names
    fi
}

build_outdated_base_images() {
    # Get a list of base images that need to be updated or built
    ALL_BASE_IMAGES=$(docker compose -f $BASE_COMPONENTS_FILES config --images 2>/dev/null)
    ALL_BUILT_IMAGES=$(docker images --format "{{.Repository}}:{{.Tag}}")

    BASE_IMAGES_TO_BUILD=""
    for container in $CONTAINERS_TO_RUN; do
        # Handle services who's base images do not have matching names (e.g. excillum's base is epics)
        if [[ $container == "excillum" ]]; then
            container="epics"
        fi

        # Go to the next container if this one does not have a base image
        base_image=$(echo "$ALL_BASE_IMAGES" | grep $container)
        if [[ $base_image == "" ]]; then
            continue
        fi
        
        latest_base_image_exists=$(echo "$ALL_BUILT_IMAGES" | grep $base_image)
        if [[ $latest_base_image_exists == "" ]]; then
            BASE_IMAGES_TO_BUILD="$BASE_IMAGES_TO_BUILD $container"
        fi
    done

    # Only rebuild base images outdated or unbuilt base images if we're not trying to run docker compose config
    if [[ $BASE_IMAGES_TO_BUILD != "" && $(echo $COMMAND | grep config) == "" ]]; then
        echo "Need to update the base components:$BASE_IMAGES_TO_BUILD"
        docker compose -f $BASE_MACHINE_FILE -f $BASE_COMPONENTS_FILES build $BASE_IMAGES_TO_BUILD
    fi
}

source scripts/helper_functions.sh

BASE_MACHINE_FILE="settings/machines/base_machine/compose.base-machine.yml"
BASE_COMPONENTS_FILES="settings/machines/compose.base-components.yml"
ENV_FILE=$(get_base_environment_file)
SETTINGS_FILE=$(get_selected_settings_config)

# Check if the base machine file exists in the expected directory if not then set to the
# new version spot.
if [ ! -f $BASE_MACHINE_FILE ]; then
    BASE_MACHINE_FILE="machines/compose.base-machine.yml"
fi

if [ ! -f $BASE_COMPONENTS_FILE ]; then
    BASE_COMPONENTS_FILE="machines/compose.base-machine.yml"
fi

# Create the settings file if it doesn't exist
if [[ ! -f $SETTINGS_FILE ]]; then
    echo "Settings file $SETTINGS_FILE does not exist. Creating one and linking it to the default."
    ./scripts/select_settings.sh
fi

# Check for optional flags
MACHINE_NAME=""
COMPOSE_FLAGS=""

while getopts 'hm:tp:' flag; do
    case $flag in
    h) 
        echo "$usage"
        exit
        ;;
    m) MACHINE_NAME=$OPTARG ;;
    t) ENV_FILE="settings/Docker_env_test.list" ;;
    p) COMPOSE_FLAGS="--profile $OPTARG" ;;
    esac
done

# Remove the optional arguments from the input and get the rest of the arguments
shift $(($OPTIND - 1))
COMMAND=$@

# Default to "docker-compose up -d" if no commands are supplied
if [ "$COMMAND" == "" ]; then
    COMMAND="up -d"
fi

# If a machine name was passed in, change the settings file to match
if [[ $MACHINE_NAME != "" ]]; then
    SETTINGS_FILE=$(get_config_file $MACHINE_NAME)
fi

# Export variables from our files into this environment so compose can use variable substitution
set -a

# Only sources the settings file if it exists, this only happens rarely when testing.

# We source the settings file twice here to make sure that the $MACHINE variable is updated before initializing the $ENV_FILE,
# since some of the variables are equal to $MACHINE
if [ -f $SETTINGS_FILE ]; then
    source $SETTINGS_FILE
fi

source $ENV_FILE

if [ -f $SETTINGS_FILE ]; then
    source $SETTINGS_FILE
fi
set +

if [[ $MACHINE_NAME == "" ]]; then
    # Get the machine serial and try to find the compose file if not then default to the original format.
    machine_serial=$(get_machine_serial)
    MACHINE_FILE=$(get_compose_file $machine_serial)

    if [[ $MACHINE_FILE == "" ]]; then
        MACHINE_FILE="machines/compose.$MACHINE.yml"
    fi
else
    MACHINE_FILE=$(get_compose_file $MACHINE_NAME)
fi

# Find the machine's compose file
if [ ! $MACHINE_FILE ]; then
    echo "ERROR: The compose file for $MACHINE_SERIAL ($MACHINE_FILE) does not exist."
    echo "Exiting the program."
    exit 1
fi

CONTAINERS_TO_RUN=$(cat $MACHINE_FILE | grep container_name | awk '{print $2}' | sort -u)
remove_conflicting_containers
# build_outdated_base_images

FULL_COMMAND="
    docker compose -f $BASE_MACHINE_FILE -f $MACHINE_FILE $COMPOSE_FLAGS $COMMAND
"
echo $FULL_COMMAND
eval $FULL_COMMAND
