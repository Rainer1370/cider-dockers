#!/bin/bash
export EPICS_CA_SERVER_PORT=$ioc_port_name
cd ioc_boot_path

source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

eval "$PROCSERV_CMD ioc_name $telnet_port_name ./st.cmd"