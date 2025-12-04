#!/bin/bash
export EPICS_CA_SERVER_PORT=$SHADOBOX_PORT

# Create fly scan attributes file
sed 's/apx1:m1.RBV/apx1:spii:TriggerPosition/' /opt/epics/Shadobox_XRM_Attributes.xml > /opt/epics/Flyscan_XRM_Attributes.xml
sed 's/apx1:m1.RBV/apx1:spii:TriggerPosition/' /opt/epics/Shadobox_XRM_Attributes.xml > /opt/epics/fly_scan/Shadobox_XRM_Attributes.xml

# Start the shadobox IOC
cd /opt/epics/synApps/support/areaDetector-R3-14/ADTeledyne/iocs/teledyneIOC/iocBoot/iocTeledyne

source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

if [[ $START_SIMDET == true ]]; then
  echo "Starting the simulated shadobox"
  /opt/epics/start_iocs/start_simulated_detector.sh;
else
  echo "Starting the real shadobox"
  eval "$PROCSERV_CMD shadobox $SHADOBOX_TL_PORT ../../bin/linux-x86_64/teledyneApp st.cmd"
fi

cd -
/bin/bash
