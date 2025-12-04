#!/bin/bash
start_ioc() {
    model=$1

    if [[ $model == "E1608" ]]; then
        name=mcdaq_e1608
        start_folder="iocE1608"
        ioc_port=$MCDAQ_E1608_PORT
        telnet_port=$MCDAQ_E1608_TL_PORT
    elif [[ $model == "ETC" ]]; then
        name=mcdaq_etc
        start_folder="iocETC"
        ioc_port=$MCDAQ_ETC_PORT
        telnet_port=$MCDAQ_ETC_TL_PORT
    else
        echo "Unknown model: $model"
        exit 1
    fi

    export EPICS_CA_SERVER_PORT=$ioc_port
    logfile="$(date +%Y-%m-%d-%H%M%S).log"

    echo "Starting $name: IOC port $ioc_port, telnet port $telnet_port"
    cd $start_folder

    load_checkpoint

    eval "$PROCSERV --logstamp --timefmt=%T --logfile iocInfo/$logfile --allow --name $name $telnet_port ../../bin/linux-x86_64/measCompApp ./st.cmd"
    cd -
}
source /opt/epics/start_iocs/helper_functions.sh
start_ioc E1608

if [[ $HAS_MCDAQ_ETC == "true" ]]; then
    start_ioc ETC
fi
