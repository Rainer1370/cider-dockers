#!/bin/bash

: <<'END'
This script will generate a service file "service.sh" for a machine.
It should contain the commands for running each device's service for 
the particular machine. Finally, it adds a command to start the machine.

These commands should be called from the cider-dockers folder.

To generate a service file:

    ./scripts/generate_service.sh <machine name>

For example, to generate a service file for the demo prisma:

    ./scripts/generate_service.sh demo

NOTE: The script will look for the machine's compose file in the format:

    compose.<machine name>.yml

There are flags as options for debugging:

    -v: Verbose mode that prints out the contents of each device's service file to the cli

END

create_service_file() {
    MACHINE=$1

    compose_file=$(get_compose_file $MACHINE)
    if [[ $compose_file == "" ]] || [ ! -f $compose_file ]; then
        echo "ERROR: compose.$MACHINE.yml does not exist. A service file will not be generated."
        exit
    fi


    echo "Generating the service file for $MACHINE"
    MACHINE_SERVICE_FILE="$MACHINE_SETTINGS_FOLDER/$MACHINE/service.sh"

    if [ -f $MACHINE_SERVICE_FILE ]; then
        echo "Clearing the existing machine service file: $MACHINE_SERVICE_FILE"
        > $MACHINE_SERVICE_FILE
    else
        mkdir -p "$(dirname $MACHINE_SERVICE_FILE)"
        touch $MACHINE_SERVICE_FILE
    fi

    chmod a+x $MACHINE_SERVICE_FILE

    # Services should source settings/Docker_env.list for its environment variables
    echo """\
#!/bin/bash
# Print all statements for debugging
set -xv

source \$CIDER_REPO/settings/base_environment.config
source \$CIDER_REPO/settings/current_machine/environment.config
source scripts/templates/service_helper_functions.sh
    """ > $MACHINE_SERVICE_FILE

    # Search for "container_name" in the compose file and only retrieve the name itself
    all_containers=$(./operate_machine.sh -m $MACHINE config | sed -n 's/container_name: //p')

    # Add the command for executing each device's service file to the machine service file
    for container in $all_containers; do
        service_file="./components/$container/service.sh"

        # Only print the command if the service file exists
        if [ -f $service_file ]; then
            command=$service_file

            if [[ $container == "shadobox" ]]; then
                # Pass in additional arguments to the shadobox service file
                command="$service_file \$SHADOBOX_ETHERNET_PORT"

            elif [[ $container == "medm" || $container == "imagej" ]]; then
                # Allow xhost commands to fail without errors to prevent the machine service from failing
                command+=" || true"
            fi

            # Print the contents of each service file to the cli
            if [[ $verbose = "true" ]]; then
                echo $command
                echo $(cat $command)
                echo ""
            fi

            # Add the commands to the file
            echo $command >> $MACHINE_SERVICE_FILE
        fi
    done

    # TODO: Remove || true when we fix the basename -- b error with operate_machine
    # Start the machine as a sigray user to allow the service to call git commands
    echo """
cd \$CIDER_REPO
./operate_machine.sh start
    """ >> $MACHINE_SERVICE_FILE

    # Restart specific dockers if they have issues connecting after EMO button is pressed
    if [[ $all_containers =~ "manta" ]]; then
        echo "restart_manta_once_connected manta \$MANTA_ALIGN_CONNECTION_PV" >> $MACHINE_SERVICE_FILE
    fi

    if [[ $all_containers =~ "manta_safety" ]]; then
        echo "restart_manta_once_connected manta_safety \$MANTA_SAFETY_PV_NAME" >> $MACHINE_SERVICE_FILE
    fi

    # Sample Y doesn't get reset from saves after a power-cycle restarting afterwards
    if [[ $all_containers =~ "apx1" ]]; then
        echo "restart_service apx1" >> $MACHINE_SERVICE_FILE
    fi
}

MACHINE=$1

# Get the rest of the arguments
shift
FLAGS=$@

# Interpret the flags
verbose="false"
while getopts 'v' flag; do
  case "${flag}" in
    v) verbose='true' ;;
  esac
done

source scripts/helper_functions.sh

if [[ $MACHINE == "all" ]]; then
    # Ignore base files like base-components and base-machine
    ALL_MACHINE_FOLDERS=$(find $MACHINE_SETTINGS_FOLDER -mindepth 1 -maxdepth 1 -type d -exec basename {} \;)
    for MACHINE in $ALL_MACHINE_FOLDERS; do
        if [[ $MACHINE != "base_machine" ]]; then
          create_service_file $MACHINE
        
          echo ""
        fi
    done
else
    create_service_file $MACHINE
fi
