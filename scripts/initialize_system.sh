#!/bin/bash
usage="Usage: $(basename "$0") [options] machine_serial_number

Set up the computer for running the CIDER dockers. Can be re-run to
update the computer with the latest settings.

machine_serial_number: The serial number of the machine (e.g. mx-4122)

Options:
    -h:     Display help text and options
    -t:     Use the test environment file
    -x:     Do not install online or development dependencies
"

source scripts/helper_functions.sh
CIDER_REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

set_hostname() {
    serial=$1

    # Hostname is already set or no serial has been passed in
    current_hostname=$(hostname | awk -F. '{print $1}')
    if [[ $current_hostname == $serial || $serial == "" ]]; then
        return
    fi

    printf "Do you want to set the hostname to $serial [y/n]? "
    read answer

    if [[ $answer == "y" ]]; then
        echo "Setting hostname to $serial"        
        sudo hostnamectl set-hostname ${serial}.sigray.hq
    fi
}

set_up_environment() {
    # Sync environment variables with docker's
    add_environment_to_bash ~/.bashrc
    get_bitbucket_app_password
    source ~/.bashrc
}

create_user_group_sigray() {
    if id -u sigray >/dev/null; then
      user_exists=true
    fi

    if getent group sigray >/dev/null; then
      group_exists=true
    fi

    if [[ $user_exists && $group_exists ]]; then
      echo "User sigray and group sigray already exist."
      return
    fi

    if [[ "$LINUX_DISTRO" == "Rocky Linux" ]]; then
        sudo groupadd --gid $SIGRAY_GID sigray
        sudo adduser -u $SIGRAY_GID --gid sigray sigray
    elif [[ "$LINUX_DISTRO" == "Ubuntu" ]]; then
        sudo addgroup --gid $SIGRAY_GID sigray
        sudo adduser -u $SIGRAY_GID --disabled-password --gecos "" --force-badname --ingroup sigray sigray
    else
        echo "Unknown Linux distribution: $LINUX_DISTRO. Exiting."
        exit 1
    fi

    # Show sigray's UID and groups
    id sigray
}

create_all_files_and_folders() {
  # Create our data folders with the correct permissions
  echo "Creating data folders for all containers in $IOC_DATA"
  ALL_CONTAINERS=$(./operate_machine.sh config | grep iocData | grep source | awk -F/ '{print $5}')
  create_ioc_data_files "$ALL_CONTAINERS" $IOC_DATA

  # Creates folders with permissions needed for autosave and log tests to pass
  test_component_list=""
  for component in $(ls components); do
      next_component_all=$(./operate_device.sh $component all config | grep iocData | grep source | awk -F/ '{print $5}')
      next_component_no_dups=$(echo " $next_component_all" | xargs -n1 | sort -u | xargs)
      test_component_list+=" $next_component_no_dups"
  done

  test_dest=$CIDER_REPO/test/output/iocData
  echo "Creating test data folders for all containers in $test_dest"
  create_ioc_data_files "$test_component_list" $test_dest

  # Creating a mdaFiles folder so that scans can run
  echo "Setting permissions for /data1 folder"
  sudo mkdir -p /data1/mdaFiles
  sudo chmod a+rw /data1

  # Add a link to $IOC_DATA from the repo to make it easier to view the log files
  ln -sf $IOC_DATA $CIDER_REPO

  echo "iocData is at: $IOC_DATA"
  ls -l $IOC_DATA
}

create_ioc_data_files() {
    ALL_CONTAINERS=$1
    ioc_data=$2

    sudo mkdir -m a+rw -p $ioc_data
    for container in $ALL_CONTAINERS; do
        # Make an autosave and iocInfo folder in the container's folder
        mkdir -p $ioc_data/$container/autosave
        mkdir -p $ioc_data/$container/iocInfo

        # pxm1 has a tomoscan IOC and a tomoscan server IOC
        if [[ $container == "pxm1" ]]; then
            mkdir -p $ioc_data/tomoscan/autosave
            mkdir -p $ioc_data/tomoscan/iocInfo
            mkdir -p $ioc_data/tomoscan/autosave_tomoscan
        fi

        # Shadobox also has a log folder
        if [[ $container == "shadobox" ]]; then
            mkdir -p $ioc_data/$container/log
        fi
    done
}

get_bitbucket_app_password() {
    # Don't ask for the password if there is something in the file
    if [[ -s $CIDER_REPO/bitbucket_app_password.txt ]]; then
        return
    fi

    read -p "What is your Bitbucket app password?: " pass
    echo "$pass" > $CIDER_REPO/bitbucket_app_password.txt
}

set_up_portainer() {
    echo "Setting up portainer"
    if [[ $(docker volume list | grep portainer_data) == "" ]]; then
        docker volume create portainer_data
    fi

    if [[ $(docker ps | grep portainer) == "" && $(whoami) != "root" ]]; then
        docker run -d -p 8000:8000 -p 9443:9443 -p 9000:9000 --name portainer --restart=always -v /var/run/docker.sock:/var/run/docker.sock -v portainer_data:/data portainer/portainer-ce:latest
    fi
}

disable_old_startup_services() {
    echo "Disabling old services"

    old_services="apx1 archiver manta manta_safety meerUSB teledyne xspress3 xrf1 ioc_all"
    all_services=$(systemctl list-unit-files --state=enabled)
    for service in ${old_services}; do
        if [[ $(echo $all_services | grep $service) != "" ]]; then
            echo "   ${service}.service"
            sudo systemctl disable ${service}.service
        fi
    done
}

disable_firewall() {
    # Allow us to discover genicam cameras + allow Windows to view Samba data drive
    sudo systemctl disable firewalld.service
    sudo systemctl stop firewalld.service
}

link_sigray_service() {
    service_path=$1
    service_name=$(basename $service_path)

    pushd $CIDER_REPO > /dev/null

    destination_path="/etc/systemd/system/${service_name}"

    root_mount_point=$(df --output=target "$CIDER_REPO" | tail -1)
    if [[ ${root_mount_point} != '/' ]]; then
        echo "Copying service file instead of linking."
        sudo cp -fv --remove-destination $service_path $destination_path
    else
      if [[ -e $destination_path && ! -L $destination_path ]]; then
          sudo rm -f $destination_path
      fi

      sudo systemctl link $service_path
    fi

    sudo systemctl daemon-reload
    sudo systemctl enable ${service_name}
    sudo systemctl start ${service_name}

    popd > /dev/null
}

fix_service_permission_issues() {
    service_path=$1
    service_name=$(basename $service_path)

    echo "Failed to start service due to permission issues."
    echo "Creating and applying SELinux policy module for service: $service_name"

    sudo audit2allow -a -M ${service_name}
    sudo semodule -i "${service_name}.pp"
    # Clean up extra files
    sudo rm -f "${service_name}.pp"
    sudo rm -f "${service_name}.te"

    link_sigray_service $service_path
}

set_up_automatic_startup() {
    # Set up systemd services
    echo "Setting up automatic startup"

    sigray_service='machine_service_files/sigray_iocs.service'

    link_sigray_service $sigray_service

    recent_errors=$(journalctl -b -u sigray_iocs.service --since "10s ago" | grep "Failed to open")
    if [[ -n "${recent_errors}" ]]; then
        fix_service_permission_issues $sigray_service
    fi


    # Start MEDM at login
    mkdir -p ~/.config/autostart
    yes | cp ~/Desktop/Medm.desktop ~/.config/autostart/Medm.desktop
    echo ""

    # Make desktop shortcuts source our environment
    touch ~/.profile
    add_environment_to_bash ~/.profile

    disable_old_startup_services
}

create_desktop_shortcuts() {
    source ./scripts/generate_start_scripts.sh
}

# Get optional arguments
ENV_FILE=settings/base_environment.config
include_all_packages=true

if [ ! -f $ENV_FILE ]; then
    ENV_FILE=settings/Docker_env.list
fi

while getopts 'htx' flag; do
    case $flag in
        h)
            echo "$usage"
            exit
            ;;
        t) ENV_FILE="settings/Docker_env_test.list" ;;
        x) include_all_packages=false
    esac
done
shift $(( $OPTIND - 1 ))

MACHINE_ID=$1
if [[ -z $MACHINE_ID ]]; then
    MACHINE_ID=offline-dockers
fi

create_user_group_sigray

if [[ $include_all_packages == true ]]; then
    ./scripts/install_dev_dependencies.sh
fi

set_hostname $MACHINE_ID

# Setup our environment variables and machine settings
source scripts/select_settings.sh $MACHINE_ID
set_up_environment

# Overwrite the environment file for tests
source $ENV_FILE

create_all_files_and_folders
set_up_portainer

set_up_automatic_startup
disable_firewall

# Open firefox and archiver for bookmarking if there's a display
if xhost >& /dev/null; then
  echo "Set up portainer and bookmark portainer and archiver"
  ./scripts/templates/portainer.sh
  ./scripts/templates/open_archiver.sh
else
  echo "Running in headless mode"
fi

create_desktop_shortcuts
