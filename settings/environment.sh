#!/bin/bash
usage="Usage: $(basename "$0") [CIDER_REPO_PATH]

Script with required environment variables for CIDER.
Sourcing this file or putting it in your .bashrc file will sync your local
environment with the EPICS variables used by the CIDER dockers.
"

set -a
# CIDER is the parent folder of this script
export CIDER_REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Export EPICS variables
source $CIDER_REPO/settings/base_environment.config
source $CIDER_REPO/settings/current_machine/environment.config
set +a