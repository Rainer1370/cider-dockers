#!/bin/bash
source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

export EPICS_CA_SERVER_PORT=$MEER_PORT
eval "$PROCSERV_CMD meer $MEER_TL_PORT ./st.cmd.usb; /bin/bash"
