#!/bin/bash
usage="Usage: $(basename "$0") DETECTOR_ARAVIS_NAME

Create the GenICam xml file for a GenICam and Aravis-compatible detector using aravis's arv-tool.
The name must match the names that Aravis can see. If it's an ethernet device,
the IP address will suffice. The name that is passed in will be the name of the generated xml file.

For example, if Aravis sees a camera called 'Teledyne DALSA-ShadoBoxHS-2022823258 (10.0.1.125)' is avaialble,
you can get its GenICam xml file with either of the following commands:

    ./$(basename "$0") 10.0.1.125
    ./$(basename "$0") Teledyne DALSA-ShadoBoxHS-2022823258

The first will generate a 10.0.1.125.xml file. The second will generate a Teledyne DALSA-ShadoBoxHS-2022823258.xml file. Both will have
the same contents.

Options:
-h  Display help text and options
"

DETECTOR_ARAVIS_NAME=$1

if [[ $DETECTOR_ARAVIS_NAME == "" ]]; then
    echo "$usage"
    exit
fi

while getopts 'h' flag; do
    case $flag in
    h)
        echo "$usage"
        exit
        ;;
    esac
done

FOLDER_FOR_GENERATED_FILES=$CIDER_REPO/components/aravis/generated_files
mkdir -p $FOLDER_FOR_GENERATED_FILES

# Start the aravis-base container for arv-tool
cd $CIDER_REPO
./operate_machine.sh up -d sigray-iocs

# Try getting a genicam xml file
output=$(docker exec sigray_iocs arv-tool-0.8 -n $DETECTOR_ARAVIS_NAME genicam)

# Exit and give the user a list of available names if we failed to get the genicam file
output_is_xml=$(echo "$output" | grep "<Category Name=")
if [[ $output_is_xml == "" ]]; then
    echo >&2 $output
    echo >&2 "Output is not an xml file. Detector name may be wrong."
    echo -n "Here are the currently available device names:"
    echo ""
    echo $(docker exec sigray_iocs arv-tool-0.8 -d all)
    docker stop sigray_iocs
    exit 1
fi

# Add the generated xml file to our folder and tell the user where to find it
GENERATED_FILE_PATH="$FOLDER_FOR_GENERATED_FILES/$DETECTOR_ARAVIS_NAME.xml"
echo "$output" >$GENERATED_FILE_PATH
echo "Genicam xml file was generated in $GENERATED_FILE_PATH"
docker stop sigray_iocs
