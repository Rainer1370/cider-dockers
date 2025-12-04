#!/bin/bash
usage="Usage: $(basename "$0")

Loads the sigray base image from the $IOC_DATA/sigray_base:$SIGRAY_BASE_TAG.
"

docker load -i $IOC_DATA/sigray_base-$SIGRAY_BASE_TAG.tar