#!/bin/bash

start_ioc() {
  cd /opt/epics/synApps/support/areaDetector-R3-14/ADTucsen/iocs/tucsenIOC/iocBoot/iocTucsen

  load_checkpoint
  ./start_iocs.sh
}

start_tucsen_demo_app() {
  cd /opt/epics/synApps/support/areaDetector-R3-14/ADTucsen/tucsenSupport/sdk_2024/ubuntu18.04_20240628/TUCamSample
./TUCamSample
}
source /opt/epics/start_iocs/helper_functions.sh
export EPICS_CA_SERVER_PORT=$TUCSEN1_PORT

if [[ $START_TUCSEN_DEMO == true ]]; then
  echo "Starting the tucsen demo app TUCamSample";
  start_tucsen_demo_app;
else
  echo "Starting the tucsen IOC"
  start_ioc;
fi
