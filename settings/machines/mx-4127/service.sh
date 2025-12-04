#!/bin/bash
# Print all statements for debugging
set -xv

source $CIDER_REPO/settings/base_environment.config
source $CIDER_REPO/settings/current_machine/environment.config
source scripts/templates/service_helper_functions.sh
    
./components/andor/service.sh
./components/medm/service.sh || true
./components/meer/service.sh
./components/pxm1/service.sh
./components/shadobox/service.sh $SHADOBOX_ETHERNET_PORT
./components/sigray_base/service.sh
./components/tucsen/service.sh

cd $CIDER_REPO
./operate_machine.sh start
    
restart_manta_once_connected manta $MANTA_ALIGN_CONNECTION_PV
