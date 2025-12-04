#!/bin/bash -i
source /etc/bashrc
eval "$(conda shell.bash hook)"
conda activate pydm
HOSTSHORT=$(echo ${HOSTNAME^^}: | cut -d '.' -f 1)
IOCNAME=$(ps auxwww | grep st.cmd | grep motion | grep bash | awk '{split($15,a,"/"); print a[5]}')
MACROS="DEV=$HOSTSHORTDMC01, MNAMES=MOTORS1.ini, IOC=$IOCNAME"
echo ""
echo "  Running IOC: $IOCNAME"
echo ""

pushd /opt/epics/dockers/docker-src-motion/screens/pydm  >/dev/null
pydm --hide-nav-bar --hide-menu-bar --hide-status-bar -m "$MACROS" dmc_motors.py &
#pydm --hide-nav-bar --hide-menu-bar --hide-status-bar -m "$MACROS" 1.py &
popd  >/dev/null
