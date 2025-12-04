#!/bin/bash
cd /opt/epics/synApps/iocs/xrf1/iocBoot/iocxrf1

source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

export EPICS_CA_SERVER_PORT=$PXM1_PORT
eval "$PROCSERV_CMD xrf1 $MOTION_TL_PORT ../../bin/linux-x86_64/xrf1 st.cmd"