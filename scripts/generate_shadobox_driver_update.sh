#!/bin/bash
get_python_bin() {
    echo $(poetry run which python)
}

python_bin=$(get_python_bin)
script=cider/core/shadobox_driver_update.py

if [[ $(whoami) == root ]]; then
    $python_bin $script

else
    sudo $python_bin $script
fi
