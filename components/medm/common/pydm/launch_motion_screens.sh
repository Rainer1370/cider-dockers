#!/bin/bash -i
hostname=$1
ioc_name=$2
num_galil=$3

hostshort=$(echo ${hostname^^} | cut -d '.' -f 1)
echo "  Running IOC: $ioc_name"

for i in $(seq 1 $num_galil); do
    macros="DEV=${hostshort}DMC0$i, MNAMES=MOTORS_$i.ini, IOC=$ioc_name"
    pydm --hide-nav-bar --hide-menu-bar --hide-status-bar -m "$macros" pydm/motion/dmc_motors.py &
done
