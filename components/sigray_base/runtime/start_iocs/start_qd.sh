#!/bin/bash

source /opt/epics/start_iocs/helper_functions.sh
export EPICS_CA_SERVER_PORT=$QD_PORT

if [[ $START_SIM_QD == true ]]; then
  echo "Starting the simulated qd"
  /opt/epics/synApps/support/areaDetector-R3-14/ADSimDetector/iocs/simDetectorIOC/bin/linux-x86_64/simDetectorApp st.cmd
else
  echo "Starting the real qd"
  cd /opt/epics/synApps/support/areaDetector-R3-14/xspress3/iocs/xspress3IOC/iocBoot/iocDualMini_4Channel
  load_checkpoint
  eval "$PROCSERV_CMD qd $QD_TL_PORT ./start_ioc.sh"
fi

cd -
/bin/bash