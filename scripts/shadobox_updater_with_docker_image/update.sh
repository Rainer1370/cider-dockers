#!/bin/bash
set -e

# Get the currently-used image tag
COMPONENT=shadobox

get_current_tag() {
    tag=$(docker ps -a --filter name=$COMPONENT --format "table {{.Image}}" | tail -n 1)

    if [[ $tag == "IMAGE" ]]; then
        echo "ERROR: Cannot get tag because there is no docker container for $COMPONENT" >&2
        exit 1
    fi

    echo $tag

    # Container doesn't exist. Get tag from elsewhere.
}

# Back up the current image
create_backup() {
    original_tag=$1

    image_name=$(echo $original_tag | awk -F: '{print $1}')
    timestamp=$(date +"%y%m%d")
    new_tag="$image_name:$timestamp"

    echo "Backing up $original_tag as $new_tag"
    docker tag $original_tag $new_tag
}

# Load the docker image
# Retag it to the current tag
load_docker_image() {
    original_tag=$1

    docker load -i $COMPONENT.tar

    updated_tag="sigray/iocs/$COMPONENT:latest"
    docker tag $updated_tag $original_tag

    echo "Loaded new image for $COMPONENT as $original_tag"
}

# Start dockers
start_docker() {
    docker start $COMPONENT
}

main() {
    tag=$(get_current_tag)
    create_backup $tag
    load_docker_image $tag
    start_docker
}

main