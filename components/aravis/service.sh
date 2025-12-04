#!/bin/bash

# Set USB permissions to allow any user to access the ximea camera
FILE=/etc/udev/rules.d/ximea.rules
if test -f "$FILE"; then
    echo "ximea.rules exists on host"
else
    echo "Password for installing Ximea rules to udev"
    sudo cp ./ximea.rules /etc/udev/rules.d
    sudo udevadm control --reload-rules
    sudo udevadm trigger
fi

# Increase USB buffer size since the default (16 MB) is too small for the camera
sudo tee /sys/module/usbcore/parameters/usbfs_memory_mb >/dev/null <<<0

# Activate GenTL to make the camera a Genicam provider?
export GENICAM_GENTL64_PATH=/opt/XIMEA/lib/
