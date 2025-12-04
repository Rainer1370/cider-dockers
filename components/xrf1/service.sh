FILE=pigcs2.rules
TEMPLATE_FILE_PATH=$CIDER_REPO/components/xrf1/$FILE
FILE_PATH=/etc/udev/rules.d/$FILE
if test -f "$FILE_PATH"; then
    echo "$FILE exists on host"
else
    echo "Password for installing $FILE to udev"
    sudo cp $TEMPLATE_FILE_PATH /etc/udev/rules.d
    sudo udevadm control --reload-rules
    sudo udevadm trigger
fi
