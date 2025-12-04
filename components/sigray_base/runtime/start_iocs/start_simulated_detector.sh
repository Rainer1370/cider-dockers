#!/bin/bash
echo "Starting simulated detector"
export EPICS_CA_SERVER_PORT=$SIMDET_PORT
cd /opt/epics/synApps/support/areaDetector-R3-14/ADSimDetector/iocs/simDetectorIOC/iocBoot/iocSimDetector

source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

eval "$PROCSERV_CMD simdet $SIMDET_TL_PORT ../../bin/linux-x86_64/simDetectorApp ./st_simulated_shadobox.cmd"

cd -
/bin/bash
