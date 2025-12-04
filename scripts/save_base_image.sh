#!/bin/bash
usage="Usage: $(basename "$0")

Saves the latest sigray base image as a tar file to $IOC_DATA.
"

docker save -o $IOC_DATA/sigray_base-$SIGRAY_BASE_TAG.tar sigray/base:$SIGRAY_BASE_TAG
echo "sigray_base-$SIGRAY_BASE_TAG.tar was added to $IOC_DATA."