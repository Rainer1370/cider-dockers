#!/bin/bash
load_checkpoint() {
    # Load the saved checkpoint from the relative autosave folder
    if [[ $AUTO_LOAD_CHECKPOINT == true ]]; then
        /opt/epics/load_autosave.sh -p autosave "" $CHECKPOINT_NAME
    fi
}