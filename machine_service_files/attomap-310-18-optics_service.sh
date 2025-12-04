 #!/bin/bash
# Print all statements for debugging
set -xv

source settings/Docker_env.list
source settings/selected_machine.config
    
./components/medm/service.sh || true

cd $CIDER_REPO
./operate_machine.sh up -d
    
