#!/bin/bash
# Copy start scripts to /opt/epics, to avoid having to mount individual files
cp start_iocs/* /opt/epics

#./start_xrf1.sh
# ./start_qd.sh
#./start_ximea.sh

cd /opt/epics