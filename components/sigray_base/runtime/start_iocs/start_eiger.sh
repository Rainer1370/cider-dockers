#!/bin/bash
cd /opt/epics/synApps/support/areaDetector-R3-14/ADEiger/iocs/eigerIOC/iocBoot/iocEiger2

source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

export EPICS_CA_SERVER_PORT=$EIGER_PORT
eval "$PROCSERV_CMD eiger $EIGER_TL_PORT ./st.cmd"