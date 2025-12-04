#!/bin/bash
source scripts/helper_functions.sh

# Hostname is SGRYFPS01.sigray.hq
NFS_IP="192.168.3.10"


install_git_related_items() {
  # Install git lfs and grab files for this commit
  install_packages git-lfs
  git lfs install
  git lfs pull

  # Download the device submodules to get their files
  git submodule update --init test
  git submodule update --init iocs
  git submodule update --init wiki

  # Make git blame ignore formatting commits
  git config blame.ignoreRevsFile .git-blame-ignore-revs
}

install_docker() {
  if package_is_installed docker; then
    return
  fi

  echo "# ----------------------------------------------------------------"
  echo "# INSTALL Docker CE and Docker compose"
  echo "# ----------------------------------------------------------------"
  echo "Installing Docker CE...."
  install_packages yum-utils
  sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
  install_packages --allowerasing docker-ce docker-ce-cli containerd.io
  systemctl enable --now docker
  sudo usermod -aG docker $USER
  sudo usermod -aG docker sigray
  newgrp docker
  docker --version

  echo "Docker has been installed. Please log out and log back in and re-run this script to be able to run docker commands"
  exit 1
}

update_docker_compose_above_2_26() {
  install_docker

  # Expect version to be '2.16.0' for example
  version=$(docker compose version | awk '{print $4}' | awk -Fv '{print $2}')
  minor_version=$(echo $version | awk -F. '{print $2}')
  if [[ $minor_version -lt "26" ]]; then
      echo "Updating docker compose version $version because it's below 2.26.1"
      install_packages docker-compose-plugin
fi
}

install_pyenv() {
    # Install pyenv with the correct python version
    python_version=$1

    if ! package_is_installed pyenv; then
        # Install pyenv dependencies
        # Source: https://github.com/pyenv/pyenv/wiki
        if [[ $LINUX_DISTRO == "Ubuntu" ]]; then
            install_packages build-essential libssl-dev zlib1g-dev \
            libbz2-dev libreadline-dev libsqlite3-dev curl git \
            libncursesw5-dev xz-utils tk-dev libxml2-dev libxmlsec1-dev libffi-dev liblzma-dev
        else
            install_packages gcc make patch zlib-devel bzip2 bzip2-devel readline-devel sqlite sqlite-devel openssl-devel tk-devel libffi-devel xz-devel
            install_packages xcb-util-cursor
        fi

        echo "Installing pyenv with python $python_version"
        if [[ -d ~/.pyenv ]]; then
            rm -rf ~/.pyenv
        fi
        curl https://pyenv.run | bash
        echo """# pyenv
export PYENV_ROOT=\"\$HOME/.pyenv\"
[[ -d \$PYENV_ROOT/bin ]] && export PATH=\"\$PYENV_ROOT/bin:\$PATH\"
eval \"\$(pyenv init -)\"""" >> ~/.bashrc
    fi

    # Update the shell to get the pyenv command
    source ~/.bashrc
    eval "$(pyenv init -)"
    pyenv install --skip-existing $python_version
}

set_up_poetry_environment() {
    python_version="3.11"
    install_pyenv $python_version

    # Install poetry
    poetry_version="1.8.3"
    if ! package_is_installed poetry; then
        echo "Setting up the poetry environment"
        curl -sSL https://install.python-poetry.org | python3 - --version $poetry_version

        if [[ $LINUX_DISTRO == "Ubuntu" ]]; then
            echo """# poetry
export PATH=\"~/.local/bin:\$PATH\"""" >> ~/.bashrc
            source ~/.bashrc
        fi
    fi

    # Update poetry version
    if [[ $(poetry --version | grep $poetry_version) == "" ]]; then
        echo "Updating poetry to version $poetry_version"
        poetry self update $poetry_version
    fi

    # Set up the poetry environment
    # If this doesn't work use: poetry env use $(pyenv which python --path)
    pyenv local $python_version
    poetry env use $python_version

    # Avoid poetry install hanging in Jenkins by disabling the keyring, which we don't
    # need because we don't install packages from private repositories
    # Source: https://stackoverflow.com/questions/76921371/installing-dependencies-with-python-poetry-is-stuck-on-pending
    # Source: https://github.com/python-poetry/poetry/issues/1917
    poetry config keyring.enabled false

    poetry run poetry install -n

    # Verify the poetry environment is up to date
    output=$(poetry install --dry-run 2>&1 | grep "0 installs, 0 updates, 0 removals")
    if [[ "$output" == "" ]]; then
        echo "Poetry failed to install dependencies"
        exit 1
    fi
}

install_pycharm() {
    version="2025.1.1"
    current_version=$(pycharm --version | grep Community | awk '{print $2}')
    dated_expected_version=$(date -d ${version//./-} +%s)
    dated_current_version=$(date -d ${current_version//./-} +%s)

    new_file=pycharm-community-$version
    desktop_file_name=jetbrains-pycharm-ce.desktop
    desktop_file=$CIDER_REPO/scripts/templates/$desktop_file_name


    if ! package_is_installed pycharm; then
        install_pycharm=true
        echo "Installing pycharm $version"
    elif (( $dated_current_version < $dated_expected_version )); then
        install_pycharm=true
        echo "Updating pycharm from $current_version to $version."

        # Remove the old version
        old_file=pycharm-community-$current_version
        sudo rm -rf /opt/$old_file
        sed -i "/s/$old_file/$new_file/" $desktop_file
        cp -a $desktop_file ~/.local/share/applications
        cp -a $desktop_file ~/Desktop
    else
        install_pycharm=false
        echo "Pycharm $version is already installed."
    fi

    if [[ $install_pycharm == true ]]; then
        wget "https://download.jetbrains.com/python/$new_file.tar.gz"
        sudo tar xzf pycharm-*.tar.gz -C /opt/
        sudo ln -sf /opt/$new_file/bin/pycharm /usr/local/bin/pycharm
        rm $new_file.tar.gz
    fi

    # Install plugins
    pycharm installPlugins Docker com.intellij.plugins.watcher com.github.copilot org.reloadium

    # Add the desktop shortcut
    if [[ ! -f ~/.local/share/applications/$desktop_file_name || ! -f ~/Desktop/$desktop_file_name ]]; then
        cp $desktop_file ~/.local/share/applications
        cp $desktop_file ~/Desktop

        # Allow launching
        gio set ~/Desktop/$desktop_file_name metadata::trusted true
        chmod a+x ~/Desktop/$desktop_file_name
      fi
}

install_portainer() {
    echo "Installing portainer"
    docker pull portainer/portainer-ce:latest
}

mount_network_drive() {
  network_path=$1
  drive_name=$2
  mount_path=$3
  credentials_file=$4

    # Add optics drive
    network_drive_mounted=$(cat /etc/fstab | grep $network_path)
    if [[ $network_drive_mounted != "" ]]; then
        return
    fi

    printf "Do you want to mount the $drive_name drive? [y/n]: "
    read answer
    if [[ $answer == "y" ]]; then
        # Install dependencies
        install_packages nfs-utils

        # Store credentials
        credentials_file_path="$HOME/$credentials_file"
        if [[ ! -f $credentials_file_path ]]; then
            printf "Input the credentials for this drive. Reference $credentials_file_path or Google Drive.\n"
            printf "Username: "
            read username

            printf "Password: "
            read password

            touch $credentials_file_path
            printf "username=%s\n" $username >> $credentials_file_path
            printf "password=%s\n" $password >> $credentials_file_path
        fi

        # Mount the drive
        sudo mkdir -m 777 -p $mount_path
        parameters="$mount_path cifs credentials=$credentials_file_path,vers=2.0,uid=1000,gid=1000 0 0"
        echo "$network_path $parameters" | sudo tee -a /etc/fstab
        sudo systemctl daemon-reload
        sudo mount -a

        if [[ ! -d $mount_path ]]; then
            echo "Failed to mount the drive. Exiting. You may have to remove the changes in /etc/fstab and check credentials."
            exit 1
        fi
    fi
}

mount_optics_network_drive() {
  network_path="//$NFS_IP/build/optics"
  drive_name="build/optics"
  mount_path="/w"
  credentials_file=".smbcredentials"

  mount_network_drive $network_path $drive_name $mount_path $credentials_file
}

mount_build1_drive() {
  network_path="//$NFS_IP/build1"
  drive_name="build1"
  mount_path="/mnt/build1"
  credentials_file=".jenkins_credentials"

  mount_network_drive $network_path $drive_name $mount_path $credentials_file
}

install_git_related_items
update_docker_compose_above_2_26
install_portainer

set_up_poetry_environment
echo "Refresh the terminal and type "poetry shell" to access the environment."
poetry run python -m scripts.generate_defect_files cider
make pyuic-all

install_pycharm
install_packages telnet

mount_build1_drive
mount_optics_network_drive