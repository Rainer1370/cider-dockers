#!/bin/bash

usage="Usage: $(basename "$0") [OPTIONS]

Generate start scripts and desktop shortcuts for all the components of the selected machine.
The generated desktop shortcuts will launch the generated start scripts.
By default, the start scripts will be in the "start_scripts" folder

Example: $(basename "$0")
Example: $(basename "$0") -m chroma
Example: $(basename "$0") -p ~/Desktop/start_scripts
Example: $(basename "$0") -m chroma -p ~/Desktop/start_scripts

Options:
-h          Display help text and options
-m=MACHINE  Choose a specific machine to generate start scripts for
-p=PATH     Change the location the start scripts are saved in
"

# Check for optional flags
SCRIPT_FOLDER="start_scripts"
while getopts 'hp:m:' flag; do
  case "${flag}" in
    h)
        echo "$usage"
        exit
        ;;
    p) SCRIPT_FOLDER="$OPTARG" ;;
    m) MACHINE="$OPTARG" ;;
  esac
done

source scripts/helper_functions.sh

shift $(($OPTIND - 1))

# Default to the selected machine if -m was not used
if [[ $MACHINE == "" ]]; then
    SETTINGS_FILE=$(get_selected_settings_config)

    # Create the settings file if it doesn't exist
    if [[ ! -f $SETTINGS_FILE ]]; then
        echo "Settings file $SETTINGS_FILE does not exist. Creating one and linking it to the default."
        ./scripts/select_settings.sh
    fi
fi

local_medm_script_exists() {
    if [[ -f $local_medm_script ]]; then
        echo "True"
        return 0
    else
        echo "False"
        return 1
    fi
}

create_start_script() {
    SCRIPT_FOLDER=$1
    MACHINE=$2
    container=$3
    start_script="$SCRIPT_FOLDER/start_$container.sh"

    # Need to move into the folder first to access operate_machine.sh
    echo "#!/bin/bash" > $start_script
    echo "cd $CIDER_REPO" >> $start_script
    echo "source settings/environment.sh" >> $start_script

    # TODO: Remove this when I figure out how to get medm to start at boot
    if [[ $container == "medm" ]]; then
        echo "xhost local:root" >> $start_script
    elif [[ $container == "qd-calibrate" ]]; then
        echo '$CIDER_REPO/scripts/templates/open_qd_calibrate.sh' >> $start_script
    elif [[ $container == "archiver" ]]; then
        echo '$CIDER_REPO/scripts/templates/open_archiver.sh' >> $start_script
    fi

    # Get the correct compose file based on the version
    machine_serial=$(get_machine_serial)

    # Default to the settings file's machine if it's not specified
    if [[ $MACHINE == "" ]]; then
        command="./operate_machine.sh up -d --force-recreate --no-deps $container"
    else
        command="./operate_machine.sh -m $machine_serial up -d --force-recreate --no-deps $container"
    fi

    # Replace the file's contents with the command
    echo $command >> $start_script
    chmod a+x $start_script
}

create_desktop_shortcut() {
    SCRIPT_FOLDER=$1
    container=$2

    if [[ $(whoami) == "root" ]]; then
        echo "User is root, so a desktop shortcut will not be generated"
        return
    fi

    # Don't create shortcuts for base images
    if [[ $(echo $container | grep base) || $(echo $container | grep epic) ]]; then
        return
    fi

    # Capitalize the container name
    shortcut=~/.local/share/applications/${container^}.desktop
    
    # Components with a numbered suffix should use an icon without the suffix (e.g. basler2 uses basler.png)
    icon_root="$CIDER_REPO/icons"
    icon=$container
    if [[ $(ls icons | grep $icon) == "" ]]; then
        icon=$(echo $icon | sed 's/[0-9]*$//') # Remove any trailing numbers
        if [[ $(ls icons | grep $icon) == "" ]]; then
            icon="medm"
            echo "$container does not have an icon. Setting its icon to the default icon."
        fi
    fi

    # Can't show terminal when using local medm; otherwise, the processes die when the terminal close
    if [[ -f $local_medm_script || $container == "CIDER"  || $container == "portainer" ]]; then
      show_terminal=false
    else
      show_terminal=true
    fi
    
    echo "[Desktop Entry]
Version=1.0
Type=Application
Terminal=$show_terminal
StartupNotify=true
Icon=${icon_root}/${icon}.png
Name=${container^}
Exec=$CIDER_REPO/$SCRIPT_FOLDER/start_$container.sh" > $shortcut

    chmod a+rx $shortcut

    # Copy with the same permissions
    cp -p $shortcut ~/Desktop

    # Allow launching
    gio set ~/Desktop/${container^}.desktop metadata::trusted true
    chmod a+x ~/Desktop/${container^}.desktop
}

create_shortcuts_for_components() {
    echo "Generating the launch scripts for $MACHINE."
    echo "WARNING: This will replace any existing launch scripts."

    # Search for "container_name" in the compose file and only retrieve the name itself
    if [[ $MACHINE == "" ]]; then
        all_containers=$(./operate_machine.sh -p tools config | sed -n 's/container_name: //p')
    else
        machine_serial=$(get_machine_serial)
        all_containers=$(./operate_machine.sh -m $machine_serial -p tools config | sed -n 's/container_name: //p')
    fi

    if [[ $all_containers == "" ]]; then
        echo "Could not get all containers for $MACHINE"
        exit 1
    fi

    local_medm_script="$CIDER_REPO/components/medm/$MEDM_VARIATION/start_local_medm_screens.sh"

    # Create the launch script for each container/device
    mkdir -p $SCRIPT_FOLDER
    rm -rf $SCRIPT_FOLDER/*
    for container in $all_containers; do
        create_start_script "$SCRIPT_FOLDER" "$MACHINE" "$container"
        create_desktop_shortcut $SCRIPT_FOLDER $container
    done
}

create_shortcuts_for_non_components() {
    # Generate a Portainer shortcut
    cp scripts/templates/portainer.sh $SCRIPT_FOLDER/start_portainer.sh
    create_desktop_shortcut $SCRIPT_FOLDER portainer

    # Generate a CIDER shortcut
    start_script_path=$SCRIPT_FOLDER/start_CIDER.sh
    cp -p scripts/templates/open_CIDER.sh $start_script_path
    create_desktop_shortcut $SCRIPT_FOLDER CIDER

    # Use pyinstaller if CIDER was installed via installer (and thus does not have poetry)
    gui_executable=dist/cider/cider
    if [[ -f $gui_executable ]]; then
        sed -i "/poetry/c\\${gui_executable}" $start_script_path
    fi
}

source ~/.bashrc

create_shortcuts_for_components
create_shortcuts_for_non_components
