#!/bin/bash
cd /opt/epics
ln -sf /opt/epics/extra_adl/*.adl /opt/epics/all_adl
./start_medm_screens.sh
