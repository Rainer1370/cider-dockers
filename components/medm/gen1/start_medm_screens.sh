#!/bin/bash

wmctrl -o 0,0
#medm -dg +200+50 -x -attach -macro "R=Galil,DMC=DMC01:,IOC=pxm1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,M12=L,M13=M,M14=N,M15=O,M16=P" galil_dmc_ctrl.adl &
medm -dg +2000+50 -x -attach -macro "P=DMC01:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
sleep 3
medm -dg +2000+300 -x -attach -macro "P=DMC02:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2000+550 -x -attach -macro "P=DMC03:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2000+800 -x -attach -macro "P=DMC04:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2000+1050 -x -attach -macro "P=pxm1:,M1=m1, M2=m2" motor2x.adl &
#medm -dg +500+800 -x -attach -macro "MR1=pxm1:meer0:,MR2=pxm1:meer1:,MR3=pxm1:meer2:,MR4=pxm1:meer3:,MR5=pxm1:meer4:" Prisma.adl &
medm -dg +500+800 -x -attach -macro "MR1=pxm1:meer0:,MR2=pxm1:meer1:,MR3=pxm1:meer2:,MR4=pxm1:meer3:,MR5=pxm1:meer4:" Prisma.adl &

#medm -dg +2600+50 -x -attach -macro "P=pxm1:,M1=m2,M2=m3,M3=m4" motor3x.adl &
medm -x -macro "P=pxm1:,R=TomoScan:,BEAMLINE=tomoScan_7BM" tomoScan.adl &
#medm -dg +50+800 -x -attach -macro "P=pxm1:,S=scan1,N=1" scan_full.adl &
#medm -dg +600+800 -x -attach -macro "P=pxm1:,S=scan2,N=2" scan_full.adl &
#medm -x -attach -dg +50+50 -macro "P=pxm1:meer0:" MeerstetterTECDriver.adl &
#medm -x -attach -dg +50+50 -macro "P=pxm1:meer1:" MeerstetterTECDriver.adl &
#medm -x -attach -dg +50+50 -macro "P=pxm1:meer2:" MeerstetterTECDriver.adl &
#medm -x -attach -dg +50+300 -macro "P=pxm1:meer3:" MeerstetterTECDriver.adl &
#medm -x -attach -dg +50+550 -macro "P=pxm1:meer4:" MeerstetterTECDriver.adl &
# medm -dg +1050+100 -x -attach -macro "P=13PSL1:, R=cam1:" PSL.adl
medm -dg +1050+100 -x -attach -macro "P=PHOTONIC1:, R=cam1:, C=Photonic" ADAravis.adl &
# medm -dg +1050+100 -x -attach -macro "P=13PSL1:, R=cam1:" PSL.adl &
