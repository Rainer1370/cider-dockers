#!/bin/bash

# export CAMERA_ID=$CAMERA1_ID
# export IOC_PREFIX="FLIR1"
# export PORT="FLIR"
eval "$PROCSERV_CMD flir $FLIR1_TL_PORT ../../bin/linux-x86_64/spinnakerApp st.cmd"
