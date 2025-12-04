#!/bin/bash

wmctrl -o 0,0
medm -dg +500+800 -x -cleanup -macro "MR=$HOSTSHORT:MEER, MR1=$HOSTSHORT:MEER:meer0:, MR2=$HOSTSHORT:MEER:meer1:, MR3=$HOSTSHORT:MEER:meer2:" Prisma.adl &
sleep 1
medm -dg +200+50 -x -attach -macro "R=Galil,DMC=DMC01:,IOC=xcl1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,M12=L,M13=M,M14=N,M15=O,M16=P" galil_dmc_ctrl.adl &
medm -dg +2000+50 -x -attach -macro "P=DMC01:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2000+300 -x -attach -macro "P=DMC02:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2150+650 -x -attach -macro "P=pxm1:,M=m1" motorx.adl &
medm -x -attach -macro "P=pxm1:, R=TomoScan:, BEAMLINE=tomoScan_7BM" tomoScan.adl &
medm -x -attach -macro "P=pxm1:, R=flyscan:" Teledyne_Fly_Scan.adl &
medm -x -attach -macro "P=EIG1:, R=cam1:, NAME=Eiger" camera_properties.adl &
