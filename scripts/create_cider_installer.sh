#!/bin/bash
copy_with_progress() {
    rsync -ahr --info=progress2 --no-inc-recursive "$@"

    if [[ $? != 0 ]]; then
        echo "Failed to copy $@"
        exit 1
    fi
}

save_docker_image() {
  docker_tag=$1
  versioned_file_name=$2
  generic_file_name=$3

  echo "Saving $docker_tag"

  # Skip saving if the image was already exported (mostly for sigray-base, which doesn't change often)
  cached_file_path=$cache_dir/$versioned_file_name
  if [[ ! -f $cached_file_path ]]; then
      docker save -o $cached_file_path $docker_tag
  fi

  output_file_path=$output_folder/$generic_file_name
  copy_with_progress $cached_file_path $output_file_path
}

save_all_docker_images() {
  echo "Copying docker images"
  save_docker_image sigray/base:$SIGRAY_BASE_TAG sigray_base-$SIGRAY_BASE_TAG.tar sigray_base.tar
  save_docker_image sigray/qd_calibrate:$REMOTE_TAG qd_calibrate-$REMOTE_TAG.tar qd_calibrate.tar
  save_docker_image portainer/portainer-ce portainer.tar portainer.tar

  # Export ubuntu to prevent sigray-base from failing to build offline
  docker pull ubuntu:18.04
  docker pull ubuntu:22.04
  save_docker_image ubuntu:18.04 ubuntu-18.04.tar ubuntu-18.04.tar
  save_docker_image ubuntu:22.04 ubuntu-22.04.tar ubuntu-22.04.tar
}

download_docker() {
  # Source: https://gist.github.com/ShockwaveNN/2e37d61fa04e19ba814667b05502bc1c
  # TODO: Pin the versions when I can test this on Rocky Linux 9
  sudo dnf download --downloaddir=$output_folder docker-ce docker-ce-cli containerd.io && chmod a+rwx $output_folder/*.rpm
}

download_docker_compose() {
  version=2.27.0

  # Check if the version is already downloaded
  if [[ -f $cache_dir/docker-compose ]]; then
    echo "Docker compose already downloaded. Skipping download."
    return
  fi

  # Source: https://stackoverflow.com/questions/53578634/how-to-install-docker-compose-offline
  # Source: https://docs.docker.com/compose/install/linux/#install-the-plugin-manually
  echo "Downloading docker compose"
  curl -SL https://github.com/docker/compose/releases/download/v$version/docker-compose-linux-x86_64 -o $cache_dir/docker-compose
  cp $cache_dir/docker-compose $output_folder/docker-compose
  chmod a+x $output_folder/docker-compose
}

add_pyinstaller_exe() {
    destination_folder=$1
    echo "Generating the pyinstaller GUI"

    # Export the current tag to be used in the pyinstaller command
    export TAG=$CURRENT_TAG
    poetry run pyinstaller cider.spec --distpath "$destination_folder/dist" --noconfirm
    if [[ $? != 0 ]]; then
        echo "Failed to generate the pyinstaller GUI"
        exit 1
    fi
}

# Update our environment variables and create the dockers
source ~/.bashrc

# Set optional arguments
CURRENT_TAG=""
cache_dir=$IOC_DATA

while getopts 't:' flag; do
    case $flag in
    t) CURRENT_TAG=$OPTARG ;;
    esac
done

# Remove optional args from the input and get the rest of the arguments
shift $(($OPTIND - 1))

source scripts/helper_functions.sh
CURRENT_MACHINE=$(get_machine_serial)

./scripts/select_settings.sh offline-dockers

# Update the environment with the offline-dockers settings
source ~/.bashrc

./operate_machine.sh -p "\*" config --services
./operate_machine.sh -p "\*" build
if [[ $? != 0 ]]; then
    echo "Failed to build the docker images. Exiting."
    exit 1
fi


parent_folder=$1

if [[ $CURRENT_TAG == "" ]]; then
    CURRENT_TAG=$TAG
fi

if [[ $parent_folder == "" ]]; then
    output_folder=dist/installer/cider-$CURRENT_TAG
else
    output_folder=$parent_folder/cider-$CURRENT_TAG
fi
echo "The output will be stored in $output_folder."

mkdir -m a+rw -p $output_folder

echo "Copying cider-dockers"
cider_repo=$output_folder/cider-dockers
mkdir -p $cider_repo
copy_with_progress --exclude={"build","dist",".logs","iocData"} . $cider_repo

save_all_docker_images

# Reset the machine to the original machine
./scripts/select_settings.sh $CURRENT_MACHINE

download_docker
download_docker_compose

echo "Copying setup script"
copy_with_progress scripts/installer/* $output_folder

add_pyinstaller_exe $cider_repo
