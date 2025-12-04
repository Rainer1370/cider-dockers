#!/bin/bash
source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

export EPICS_CA_SERVER_PORT=$ZEBRA_PORT
PREFIX=ZEBRA1
eval "$PROCSERV_CMD zebra $ZEBRA_TL_PORT iocs/test/bin/linux-x86_64/sttest.sh $PREFIX"
./zebraGui/zebraGui $PREFIX &