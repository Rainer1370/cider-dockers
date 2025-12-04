#!/bin/bash
source /opt/epics/start_iocs/helper_functions.sh
load_checkpoint

# Adds a delay to give manta time to fully release its resources--otherwise it won't show up as available until it's restarted twice
sleep 2s
export EPICS_CA_SERVER_PORT=$MANTA_ALIGN_PORT
eval "$PROCSERV_CMD manta $MANTA_ALIGN_TL_PORT ../../bin/linux-x86_64/vimbaApp st.cmd; /bin/bash"
