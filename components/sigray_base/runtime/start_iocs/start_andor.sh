#!/bin/bash
source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

export EPICS_CA_SERVER_PORT=$ANDOR_PORT
eval "$PROCSERV_CMD andor $ANDOR_TL_PORT ../../bin/linux-x86_64/andorCCDApp st.cmd"