#!/bin/bash
cider_parent="/opt/epics/dockers"
cider_repo="$cider_parent/cider-dockers"

migrator_backup_location="/tmp/migrator-cider-dockers"
migrator_local_changes="$migrator_backup_location/migrator_local_changes"
HAS_CIDER=false

check_dependencies() {
  which docker >/dev/null 2>&1
  if [[ $? != 0 ]]; then
    echo "Docker is not installed. Please follow the README to install it."
    exit 1
  fi
  
  docker compose version >/dev/null 2>&1
  if [[ $? != 0 ]]; then
    echo "Docker compose is not installed. Please follow the README to install it."
    exit 1
  fi
  
}

create_cider_backup() {
  echo "Creating a backup of the current cider-dockers folder for migration in $migrator_backup_location"
  cp -a $cider_repo $migrator_backup_location
  if [[ $? == 1 ]]; then
    echo "Cannot write to $migrator_backup_location."
    exit 1
  fi

}

run_cider_migration() {
  create_cider_backup

  echo "Running cider migration"
  migrator_location="$(dirname "$0")/cider-dockers/dist/cider/migrator"
  ./$migrator_location --root_path $migrator_backup_location --skip_base_files --output_path $migrator_local_changes
  if ! (exit $?); then
    echo "Migration failed. Please check the output for details."
    printf "%s\n" "$migration_output"

    rm -rf $migrator_backup_location
    exit 1
  fi

  echo "Migration completed successfully."
}

update_cider_folder() {
  if [[ -d $cider_repo ]]; then
    HAS_CIDER=true
    echo "Stopping existing services"
    cd $cider_repo
    ./operate_machine.sh down
    cd -

    run_cider_migration

    echo "Backing up the existing cider-dockers folder"
    new_folder="$cider_repo-$(date +%Y%m%d_%H%M%S)"
    mv $cider_repo $new_folder

    if [[ $? == 1 ]]; then
      echo "Cannot write to $cider_parent. Please give it permission with chmod ugo+rw."

      rm -rf $migrator_backup_location
      exit 1
    fi
  else
      echo "Creating folders for $cider_parent"
      sudo mkdir -p $cider_parent && sudo chown -R $USER $cider_parent
  fi

  echo "Copying the new cider-dockers folder to $cider_parent"
  cp -a cider-dockers $cider_parent
  if [[ $? == 1 ]]; then
    echo "Cannot write to $cider_parent. Please give it permission with chmod ugo+rw."

    rm -rf $migrator_backup_location
    exit 1
  fi

  # Move Local Changes
  if [[ $HAS_CIDER == false ]]; then
    return
  fi

  echo "Moving local changes to new version."

  cp -a $migrator_local_changes/* $cider_repo
  if [[ $? == 1 ]]; then
    echo "Cannot write local changes."

    rm -rf $migrator_backup_location
    exit 1
  fi

  echo "Cleaning up migration files"
  rm -rf $migrator_backup_location
}

run_post_updater() {
  if [[ $HAS_CIDER == false ]]; then
    return
  fi

  post_updater=$(find . -type f -name post_updater)
  echo "Running post updater"
  ./$post_updater --root_path $cider_repo

  if [[ $? == 1 ]]; then
    echo "Post updater failed. Please check the output for details."
    exit 1
  fi
}

import_docker_images() {
  echo "Loading in docker images"
  docker load -i sigray_base.tar
  docker load -i qd_calibrate.tar
  docker load -i ubuntu-18.04.tar
  docker load -i ubuntu-22.04.tar
  docker load -i portainer.tar
}

update_local_files() {
  cd $cider_repo

  ./scripts/initialize_system.sh -x $selected_machine
  
  source ~/.bashrc
  run_post_updater

  echo "Building and recreating dockers"
  ./operate_machine.sh -p "\*" build

  echo "Starting services"
  ./operate_machine.sh up -d

  cd -
}

source cider-dockers/scripts/helper_functions.sh

selected_machine=""
if [[ -d $cider_repo ]]; then
    # Grab the selected machine if there is one
    cd $cider_repo
    selected_machine=$(get_machine_serial)
    cd -

    echo "The currently selected machine is $selected_machine"
fi

check_dependencies
update_cider_folder
import_docker_images
update_local_files
