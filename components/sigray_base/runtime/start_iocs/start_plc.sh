#!/bin/bash
cd /opt/epics/synApps/iocs/plc/iocBoot/iocplc

source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

export EPICS_CA_SERVER_PORT=$PLC_PORT
eval "$PROCSERV_CMD plc $PLC_TL_PORT ./st.cmd"
