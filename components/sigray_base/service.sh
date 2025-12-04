sudo tee /sys/module/usbcore/parameters/usbfs_memory_mb >/dev/null <<<0

# Set tucsen udev rules
FILE=/etc/udev/rules.d/tucsen.rules
if test -f "$FILE"; then
	echo "tucsen.rules exists on host"
else
	echo "Please enter the password to install Tucsen rules to udev"
	sudo cp $CIDER_REPO/components/tucsen/tucsen.rules /etc/udev/rules.d
	sudo udevadm control --reload-rules
	sudo udevadm trigger
fi