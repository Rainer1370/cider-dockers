#!/bin/bash

wmctrl -o 0,0
medm -dg +2000+50 -x -attach -macro "P=DMC01:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2000+300 -x -attach -macro "P=DMC02:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2000+550 -x -attach -macro "P=DMC03:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2000+800 -x -attach -macro "P=pxm1:,M=m2" motorx.adl &

medm -dg +2000+800 -x -attach -macro "MR=$HOSTSHORT:MEER, MR1=$HOSTSHORT:MEER:meer0:, MR2=$HOSTSHORT:MEER:meer1:, MR3=$HOSTSHORT:MEER:meer2:" Align.adl &
medm -x -macro "P=pxm1:,R=TomoScan:,BEAMLINE=tomoScan_7BM" tomoScan.adl &