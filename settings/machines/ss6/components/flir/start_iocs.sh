#!/bin/bash

start_ioc() {
    # Start the flir IOC with a unique: telnet name, and telnet port, and log file name
    name=$1
    port=$2
    eval "$PROCSERV --logstamp --timefmt=%T --logfile iocInfo/$(date +%Y-%m-%d)-$name.log --allow --name $name $port ../../bin/linux-x86_64/spinnakerApp ./st.cmd"
}

export CAMERA_ID=$FLIR1_SERIAL
export IOC_PREFIX="SP1"
export PORT="SP1"
export EPICS_CA_SERVER_PORT=$FLIR1_PORT
start_ioc flir $FLIR1_TL_PORT

export CAMERA_ID=$FLIR2_SERIAL
export IOC_PREFIX="SP2"
export PORT="SP2"
export EPICS_CA_SERVER_PORT=$FLIR2_PORT
start_ioc flir2 $FLIR2_TL_PORT

export CAMERA_ID=$FLIR3_SERIAL
export IOC_PREFIX="SP3"
export PORT="SP3"
export EPICS_CA_SERVER_PORT=$FLIR3_PORT
start_ioc flir3 $FLIR3_TL_PORT

export CAMERA_ID=$FLIR4_SERIAL
export IOC_PREFIX="SP4"
export PORT="SP4"
export EPICS_CA_SERVER_PORT=$FLIR4_PORT
start_ioc flir4 $FLIR4_TL_PORT
