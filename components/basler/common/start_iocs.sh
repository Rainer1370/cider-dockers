#!/bin/bash

start_ioc() {
    # Start the basler IOC with a unique: telnet name, and telnet port, and log file name
    name=$1
    port=$2

    echo "Starting $name with prefix $IOC_PREFIX, IP address $DETECTOR_IP, IOC port $EPICS_CA_SERVER_PORT, telnet port $port"
    eval "$PROCSERV --logstamp --timefmt=%T --logfile iocInfo/$(date +%Y-%m-%d)-$name.log --allow --name $name $port ../../bin/linux-x86_64/ADAravisApp ./st.cmd"
}

# Copy the autosave files to iocAravis/ so that the .sav files are made in autosave and not autosave/autosave_req
cp autosave_req/* .

for i in $(seq 1 $NUM_BASLERS); do
  export IOC_PREFIX="BASLER${i}"
  export AUTOSAVE_REQUEST_FILE="auto_settings$i"
  export PORT_NAME=BASLER

  variable_name=BASLER${i}_IP
  export DETECTOR_IP=${!variable_name}

  variable_name=BASLER${i}_PORT
  export EPICS_CA_SERVER_PORT=${!variable_name}

  # Fixes bug where basler could not take images larger than 500x1
  sed -i 's/epicsEnvSet(\"ENABLE_CACHING\", \"1\")/epicsEnvSet(\"ENABLE_CACHING\", \"0\")/' st.cmd

  telnet_port_variable=BASLER${i}_TL_PORT
  start_ioc basler${i} ${!telnet_port_variable}
done
