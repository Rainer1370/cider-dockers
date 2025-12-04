#!/bin/bash
usage="Usage: $(basename "$0") [Options] DETECTOR_ARAVIS_NAME

Extract the generated adl files for an Aravis-compatible detector and 
copy them to the medm folder.

It's expected that the detector name is:

    - The name used to generate the detector's xml file in create_genicam_xml
    - The capitalized version of its docker container name
    - Used in the adl files (e.g. Ximea-features-1.adl)

For example:

    - For basler: DETECTOR_ARAVIS_NAME=Basler
    - For ximea: DETECTOR_ARAVIS_NAME=Ximea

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

# Remove the optional arguments from the input
shift $(($OPTIND - 1))

# Start the detector docker container
cd $CIDER_REPO
does_machine_have_aravis=$(./operate_machine.sh config --services | grep ${DETECTOR_ARAVIS_NAME,})
if [[ $does_machine_have_aravis != "" ]]; then
    ./operate_machine.sh up -d ${DETECTOR_ARAVIS_NAME,}
else
    ./operate_device.sh aravis ${DETECTOR_ARAVIS_NAME,} up -d
fi

# Get all the adl feature files for this detector
GENICAM_FOLDER=/opt/epics/synApps/support/areaDetector-R3-14/ADGenICam
ADL_FOLDER=$GENICAM_FOLDER/GenICamApp/op/adl
ADL_FILES=$(docker exec ${DETECTOR_ARAVIS_NAME,} bash -c "ls $ADL_FOLDER/$DETECTOR_ARAVIS_NAME*")

# Copy the files to the generated_files folder
FOLDER_FOR_GENERATED_FILES=$GENICAM_FOLDER/generated_files
docker exec ${DETECTOR_ARAVIS_NAME,} cp $ADL_FILES $FOLDER_FOR_GENERATED_FILES

docker stop ${DETECTOR_ARAVIS_NAME,}
docker rm ${DETECTOR_ARAVIS_NAME,}
