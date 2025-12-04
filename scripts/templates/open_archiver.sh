#!/bin/bash
set -a
source $CIDER_REPO/settings/environment.sh
set + a

firefox http://localhost:$ARCHIVER_PORT/mgmt/ui/index.html