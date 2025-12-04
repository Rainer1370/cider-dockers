#!/bin/bash

# Set USB permissions to allow any user to access the ximea camera
FILE=/etc/udev/rules.d/meerstetter.rules
if test -f "$FILE"; then
    echo "meerstetter.rules exists on host"
else
    echo "Password for installing Ximea rules to udev"
    sudo cp ./meerstetter.rules /etc/udev/rules.d
    sudo udevadm control --reload-rules
    sudo udevadm trigger
fi
