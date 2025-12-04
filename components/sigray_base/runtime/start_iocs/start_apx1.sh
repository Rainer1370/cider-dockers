#!/bin/bash
cd /opt/epics/synApps/iocs/apx1/iocBoot/iocapx1

source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

export EPICS_CA_SERVER_PORT=$PXM1_PORT
if [[ $START_SIMMOT == true ]]; then
  echo "Starting simulated motors"
  eval "$PROCSERV_CMD apx1 $MOTION_TL_PORT ../../bin/linux-x86_64/apx1 st_simulated.cmd"
else
  echo "Starting real motors"
  eval "$PROCSERV_CMD apx1 $MOTION_TL_PORT ../../bin/linux-x86_64/apx1 st.cmd"
fi

cd -
/bin/bash
