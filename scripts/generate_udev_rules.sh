#!/bin/bash

usage="Usage: $(basename "$0") NAME USB_PORT|DEVICE_NAME [OPTIONS]

Generate a udev rule called <NAME>.rules from the USB device on /dev/ttyUSB<USB PORT>.
Note that -b is unstable since it links directly to a specific port; unplugging will make the symlink not work

Example: $(basename "$0") gamma 0 -a GAMMA01
Example: $(basename "$0") ximea 004/003 -b

Options:
 -h             Display help text and options
 -t             Run script in test mode, printing output to test/output and not setting udevadm rules
 -b             Get the device information using the dev name instead, with USB_PORT being treated as <BUS NUM>/<DEVICE NUM> from lsusb
 -a=USB_ALIAS   Generate the udev rule file with an alias so it shows up in /dev
"

RULES_FILENAME=$1
USB_PORT=$2

shift 2

if [[ $RULES_FILENAME == "" || $USB_PORT == "" ]]; then
    echo "$usage"
    exit
fi

# Get optional arguments
IS_TEST=false
USE_DEVICE_NAME=false

while getopts 'hbta:' flag; do
    case $flag in
    h)
        echo "$usage"
        exit
        ;;
    b) USE_DEVICE_NAME=true ;;
    t) IS_TEST=true ;;
    a) USB_ALIAS=$OPTARG ;;
    esac
done

# Remove the optional arguments from the input
shift $(($OPTIND - 1))

if [[ $IS_TEST == true ]]; then
    FILE_PATH=$CIDER_REPO/test/output/$RULES_FILENAME.rules
else
    FILE_PATH=/etc/udev/rules.d/$RULES_FILENAME.rules
fi

get_usb_info() {
    USB_PORT=$1
    USE_DEVICE_NAME=$2

    if [[ $USE_DEVICE_NAME == false ]]; then
        INFO=$(udevadm info /dev/ttyUSB${USB_PORT} 2>/dev/null)
    else
        INFO=$(udevadm info /dev/bus/usb/${USB_PORT} 2>/dev/null)
    fi

    SUBSYSTEM=$(echo "$INFO" | grep SUBSYSTEM | cut -d "=" -f 2)
    VENDOR_ID=$(echo "$INFO" | grep ID_VENDOR_ID | cut -d "=" -f 2)
    SERIAL_NUMBER=$(echo "$INFO" | grep ID_SERIAL_SHORT | cut -d "=" -f 2)

    echo $SUBSYSTEM $VENDOR_ID $SERIAL_NUMBER
}

generate_rules() {
    USB_PORT=$1

    read SUBSYSTEM VENDOR_ID SERIAL_NUMBER <<<$(get_usb_info $USB_PORT $USE_DEVICE_NAME)
    echo "# Generating a udev rule $RULES_FILENAME with serial $SERIAL_NUMBER on /dev/ttyUSB$USB_PORT"

    RULES='SUBSYSTEM=="'$SUBSYSTEM'"'

    if [[ $VENDOR_ID != "" ]]; then
        RULES+=', ATTRS{idVendor}=="'$VENDOR_ID'"'
    fi

    if [[ $SERIAL_NUMBER != "" ]]; then
        RULES+=', ATTRS{serial}=="'$SERIAL_NUMBER'"'
    fi

    # Sigray group should own the device
    RULES+=', GROUP="sigray"'

    # Attach symlink
    RULES+=', SYMLINK+="'$USB_ALIAS'"'
    echo $RULES
}

NEW_RULES=$(generate_rules $USB_PORT)
echo "$NEW_RULES" >$FILE_PATH
cat $FILE_PATH

if [[ $IS_TEST == false ]]; then
    echo "Reload udev rules so that $RULES_FILENAME.rules is included"
    udevadm control --reload-rules
    udevadm trigger
    sleep 0.5
fi

# Print error messages
if [[ $IS_TEST == false ]]; then
    if [[ $(ls /dev/ttyUSB$USB_PORT) == "" ]]; then
        echo "USB $USB_PORT is not connected. Please connect the USB device."
        exit 1
    fi

    if [[ ! -f $FILE_PATH ]]; then
        echo "$RULES_FILENAME.rules was not generated. Please reconnect the USB device or reboot the computer."
        exit 1
    fi

    if [[ $(ls /dev | grep $USB_ALIAS) == "" ]]; then
        echo "Failed to link $RULES_FILENAME to /dev/$USB_ALIAS"
        exit 1
    fi
fi
