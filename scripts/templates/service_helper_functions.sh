get_manta_status() {
    PV_NAME=$1
    result=$(caget $PV_NAME | awk '{print $2}')

    if [[ $result == "Connect" ]]; then
        return 0
    else
        return 1
    fi

}

restart_service() {
  SERVICE_NAME=$1
  docker restart $SERVICE_NAME
}

restart_manta_once_connected() {
    MANTA_SERVICE_NAME=$1
    MANTA_PV=$2

    # If manta is not connected, wait until it is and restart its docker
    manta_status=$(get_manta_status $MANTA_PV)
    success=0
    failure=1

    if [[ $manta_status == $failure ]]; then
        echo "Waiting until we can ping manta to reconnect to it."
        until [[ $manta_status == $success ]]; do
            manta_status=$(get_manta_status $MANTA_PV)
        done
        docker restart $MANTA_SERVICE_NAME
    else
        echo "Not restarting manta because we can ping it."
    fi
}