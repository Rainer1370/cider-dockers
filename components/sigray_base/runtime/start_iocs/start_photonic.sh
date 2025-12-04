#!/bin/bash
source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

export EPICS_CA_SERVER_PORT=$PHOTONIC_PORT
eval "$PROCSERV_CMD photonic $PHOTONIC_TL_PORT ../../bin/linux-x86_64/ADAravisApp st.cmd; /bin/bash"
