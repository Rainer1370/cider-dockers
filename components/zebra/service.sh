# Set zebra udev rules
source_file=$CIDER_REPO/components/zebra/zebra.rules
file=/etc/udev/rules.d/zebra.rules
target_folder=/etc/udev/rules.d
difference=$(diff $source_file $file)

if [[ -f $file && "$difference" == "" ]]; then
	echo "zebra.rules exists on host"
else
	echo "Please enter the password to install zebra rules to udev"
	sudo cp $CIDER_REPO/components/zebra/zebra.rules /etc/udev/rules.d
	sudo udevadm control --reload-rules
	sudo udevadm trigger
fi