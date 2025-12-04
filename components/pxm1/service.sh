#!/bin/bash
# Allow non-root users to read from the USBs so that meer in the pxm1 docker can read the temperature
# chmod a+rw /dev/ttyUSB*

FILENAME=gamma
USB_PORT=0
USB_ALIAS=GAMMA01

# $CIDER_REPO/scripts/generate_udev_rules.sh $FILENAME $USB_PORT -a $USB_ALIAS
