#!/bin/bash
cd /opt/epics/synApps/support/areaDetector-R3-14/ADTestDetector/iocs/testDetectorIOC/iocBoot/iocTestDetector

source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

export EPICS_CA_SERVER_PORT=$XIMEA_PORT
eval "$PROCSERV_CMD ximea $XIMEA_TL_PORT ./st.cmd"