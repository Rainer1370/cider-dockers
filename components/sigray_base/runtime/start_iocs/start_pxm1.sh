#!/bin/bash
cd /opt/epics/synApps/iocs/pxm1/iocBoot/iocpxm1

source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

echo "Starting pxm1"
export EPICS_CA_SERVER_PORT=$PXM1_PORT
eval "$PROCSERV_CMD pxm1 $MOTION_TL_PORT ../../bin/linux-x86_64/pxm1 st.cmd"

echo "Starting tomoscan"
cd /opt/epics/synApps/support/tomoscan/iocBoot/iocTomoScan_prisma
load_checkpoint
eval "$PROCSERV_CMD tomoscan $TOMOSCAN_TL_PORT ../../bin/linux-x86_64/tomoScanApp st.cmd"
cd -

cd -
/bin/bash
