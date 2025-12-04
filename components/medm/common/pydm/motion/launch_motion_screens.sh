#!/bin/bash -i
source /etc/bashrc
eval "$(conda shell.bash hook)"
conda activate pydm
HOSTSHORT=$(echo ${HOSTNAME^^} | cut -d '.' -f 1)
IOCNAME=$(ps auxwww | grep st.cmd | grep motion | grep bash | awk '{split($15,a,"/"); print a[5]}')
echo ""
echo "  Running IOC: $IOCNAME"
echo ""

pushd /opt/epics/dockers/docker-src-motion/screens/pydm  >/dev/null
MACROS="DEV=$HOSTSHORT:DMC01, MNAMES=MOTORS_1.ini, IOC=$IOCNAME"
pydm --hide-nav-bar --hide-menu-bar --hide-status-bar -m "$MACROS" dmc_motors.py &
MACROS="DEV=$HOSTSHORT:DMC02, MNAMES=MOTORS_2.ini, IOC=$IOCNAME"
pydm --hide-nav-bar --hide-menu-bar --hide-status-bar -m "$MACROS" dmc_motors.py &
popd  >/dev/null
