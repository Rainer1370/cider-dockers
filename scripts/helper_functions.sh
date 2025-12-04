#!/bin/bash
# Contains useful functions and constants used by all scripts

LINUX_DISTRO=$(awk -F= '/^NAME/{print $2}' /etc/os-release | tr -d \")

get_machine_serial() {
    selected_settings_config=$(get_selected_settings_config)

    # Version 1.0.0
    machine_serial=$(cat $selected_settings_config | grep MACHINE_SERIAL= | awk -F= '{print $2}' | tr -d '"')
    if [[ $machine_serial != "" ]]; then
        echo $machine_serial
        return
    fi

    # Version 0.0.1
    machine_config_file=$(readlink -f $selected_settings_config)
    machine_serial=$(basename $machine_config_file | awk -F. '{print $1}')
    echo $machine_serial
}

get_machine_from_config() {
    machine_serial=$1
    config_file=$(get_config_file $machine_serial)
    if [[ $config_file == "" ]]; then
        return
    fi

    machine=$(cat $config_file | grep MACHINE= | awk -F= '{print $2}')
    echo $machine
}

get_components() {
    # Ignore the first line of output, since it just spits out our docker command
    all_containers=$(./operate_machine.sh config --services | tail -n +2)
    echo $all_containers
}

add_environment_to_bash() {
    file=$1
    if [[ $file == "" ]]; then
        echo "No file specified"
        return
    fi

    path_to_script=$CIDER_REPO/settings/environment.sh

    # Update the path if it already exists
    if [[ $(grep settings/environment.sh $file) ]]; then
        sed -i "s|source .*|source $path_to_script|" "$file"
        return
    fi

    echo "" >> ~/.bashrc
    echo "# Exporting CIDER and EPICS environment variables to file" >> "$file"
    echo "source $path_to_script" >> "$file"
}

package_is_installed() {
  package=$1
  which $package >/dev/null
  if [[ $? -eq 0 ]]; then
    return 0
  else
    return 1
  fi
}

install_packages() {
    packages=$@
    if [[ "$LINUX_DISTRO" == "Ubuntu" ]]; then
      sudo apt-get install -y $packages
    else
      sudo dnf install -y $packages
    fi
}

version_1_0_0="1.0.0"
version_0_0_1="0.0.1"

get_version() {
    machine_serial=$1
    if [[ $machine_serial == "" ]]; then
        # Use the selected machine
        machine_file="settings/current_machine/environment.config"
    else
        machine_file="settings/machines/$machine_serial/environment.config"
    fi

    if [[ -f $machine_file ]]; then
        echo $version_1_0_0
    else
        echo $version_0_0_1
    fi
}

get_selected_settings_config() {
    version=$(get_version)
    if [[ $version == $version_1_0_0 ]]; then
        selected_settings_folder="settings/current_machine/environment.config"
    else
        selected_settings_folder="selected_settings/selected_machine.config"
    fi

    echo $(readlink -f $selected_settings_folder)

}

get_base_environment_file() {
    base_environment_file="settings/base_environment.config"
    if [[ ! -f $base_environment_file ]]; then
        base_environment_file="settings/Docker_env.list"
    fi

    echo $(readlink -f $base_environment_file)
}

get_config_file() {
    machine_serial=$1

    version=$(get_version $machine_serial)
    if [[ $version == $version_1_0_0 ]]; then
        machine_file="settings/machines/$machine_serial/environment.config"
    else
        machine_file="settings/$machine_serial.config"
    fi

    if [[ -f $machine_file ]]; then
        echo $(readlink -f $machine_file)
    fi
}

get_compose_file() {
    machine_serial=$1

    version=$(get_version $machine_serial)
    if [[ $version == $version_1_0_0 ]]; then
        machine_file="settings/machines/$machine_serial/compose.yml"
    else
        shared_machine=$(get_machine_from_config $machine_serial)
        if [[ $shared_machine != "" ]]; then
          machine_file="machines/compose.$shared_machine.yml"
        else
          machine_file="machines/compose.$machine_serial.yml"
        fi
    fi

    if [[ -f $machine_file ]]; then
        echo $(readlink -f $machine_file)
    fi
}

get_service_file() {
    machine_serial=$1

    version=$(get_version $machine_serial)
    if [[ $version == $version_1_0_0 ]]; then
        machine_file="settings/machines/$machine_serial/service.sh"
    else
        machine_file="machine_service_files/${machine_serial}_service.sh"
    fi

    if [[ -f $machine_file ]]; then
        echo $(readlink -f $machine_file)
    fi
}