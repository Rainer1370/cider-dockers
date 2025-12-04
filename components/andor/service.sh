#!/bin/bash

# Set andor udev rules
FILE=/etc/udev/rules.d/andor.rules
if test -f "$FILE"; then
	echo "andor.rules exists on host"
else
	echo "Password for installing Andor rules to udev"
	sudo docker cp andor:/etc/udev/rules.d/andor.rules /etc/udev/rules.d
	sudo udevadm control --reload-rules
	sudo udevadm trigger
fi