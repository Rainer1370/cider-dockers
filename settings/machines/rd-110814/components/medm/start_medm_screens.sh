#!/bin/bash
HOSTSHORT=$(echo ${HOSTNAME^^} | cut -d '.' -f 1)

wmctrl -o 0,0
medm -dg +500+800 -x -cleanup -macro "MR1=pxm1:meer0:,MR2=pxm1:meer1:,MR3=pxm1:meer2:,MR4=pxm1:meer3:" Prisma.adl &
sleep 1
medm -x -attach -noMsg -macro "P=$HOSTSHORT:PS1,R=HV, R1=G1,R2=G2,R3=G3,R4=F,R13=G1G3, R2F=G2F" gamma_black.adl &
medm -dg +50+50 -x -attach -macro "R=Galil,DMC=DMC01:,IOC=pxm1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,M12=L,M13=M,M14=N,M15=O,M16=P" galil_dmc_ctrl.adl &
medm -dg +600+50 -x -attach -macro "R=Galil,DMC=DMC02:,IOC=pxm1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,M12=L,M13=M,M14=N,M15=O,M16=P" galil_dmc_ctrl.adl &
medm -dg +1150+50 -x -attach -macro "R=Galil,DMC=DMC03:,IOC=pxm1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,M12=L,M13=M,M14=N,M15=O,M16=P" galil_dmc_ctrl.adl &
medm -dg +1600+50 -x -attach -macro "P=DMC01:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +1600+275 -x -attach -macro "P=DMC02:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +1600+500 -x -attach -macro "P=DMC03:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2600+50 -x -attach -macro "P=pxm1:,M1=m1,M2=m2,M3=m3,M4=m4,M5=m5,M6=m6,M7=m7,M8=m9,M9=m10" motor9x.adl &
medm -dg +50+800 -x -attach -macro "P=pxm1:,S=scan1,N=1" scan_full.adl &
medm -dg +600+800 -x -attach -macro "P=pxm1:,S=scan2,N=2" scan_full.adl &
medm -x -attach -macro "P=mcaTest:,R=Moxtek1:,M=mca1,R=serial1" mca.adl &
