#!/bin/bash

wmctrl -o 0,0
medm -dg +2000+50 -x -attach -macro "P=DMC01:, M1=A, M2=B, M3=C, M4=D, M5=E, M6=F, M7=G" motor7x.adl &
# Give time for the first screen to initialize so the other screens can attach to it to prevent a billion medm tabs
sleep 1
medm -dg +2000+250 -x -attach -macro "P=DMC02:, M1=C, M2=D, M3=E, M4=F" motor4x.adl &
medm -dg +2000+450 -x -attach -macro "P=DMC03:, M1=E, M2=F, M3=G" motor3x.adl &
medm -dg +2000+650 -x -attach -macro "P=DMC04:, M1=A, M2=B, M3=C, M4=D" motor4x.adl &
medm -dg +500+800 -x -attach -macro "MR=$HOSTSHORT:MEER,MR1=$HOSTSHORT:MEER:meer0:,MR2=$HOSTSHORT:MEER:meer1:,MR3=$HOSTSHORT:MEER:meer2:" Prisma.adl &

medm -x -attach -macro "P=pxm1:,R=TomoScan:,BEAMLINE=tomoScan_7BM" tomoScan.adl &
medm -x -attach -macro "P=MCS2:, R=asyn, PORT=SPiiPlus" /opt/epics/dockers/cider-dockers/components/medm/common/all_adl/asynRecord.adl 
