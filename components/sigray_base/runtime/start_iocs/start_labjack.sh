#!/bin/bash
cd /opt/epics/synApps/support/LabJack-master/iocBoot/iocLabJack_T7

source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

export EPICS_CA_SERVER_PORT=$LABJACK_PORT
eval "$PROCSERV_CMD labjack $LABJACK_TL_PORT ../../bin/linux-x86_64/LabJackApp st.cmd"
