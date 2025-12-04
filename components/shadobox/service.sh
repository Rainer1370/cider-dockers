#!/bin/bash

ETHERNET_PORT=$1

# Get absolute path to docker context so we can call this script from anywhere
SCRIPT_DIR=$( cd -- "$( dirname -- "${BASH_SOURCE[0]}" )" &> /dev/null && pwd )
ABSOLUTE_DOCKER_CONTEXT="$SCRIPT_DIR/common"


cd $ABSOLUTE_DOCKER_CONTEXT/DALSA/GigeV/bin
sudo ./gev_nettweak $ETHERNET_PORT
sleep 5

# Disable NIC offloading, which GiGe packets sometimes has trouble with
sudo ethtool -K $ETHERNET_PORT rx off tx off sg off tso off gso off gro off lro off