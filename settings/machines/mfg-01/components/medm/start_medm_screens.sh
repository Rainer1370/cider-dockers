#!/bin/bash
# wmctrl -o 0,0
# Galil main screen
medm -dg +1100+50 -x -cleanup -macro "R=Galil,DMC=DMC01:,IOC=apx1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,M12=L,M13=M,M14=N,M15=O,M16=P" galil_dmc_ctrl.adl &
sleep 1
medm -dg +1600+50 -x -attach -macro "R=Galil,DMC=DMC02:,IOC=apx1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,M12=L,M13=M,M14=N,M15=O,M16=P" galil_dmc_ctrl.adl &
medm -dg +2100+50 -x -attach -macro "R=Galil,DMC=DMC03:,IOC=apx1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,M12=L,M13=M,M14=N,M15=O,M16=P" galil_dmc_ctrl.adl &

# Prisma motors on the right
medm -dg +2000+50 -x -attach -macro "P=DMC01:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2000+300 -x -attach -macro "P=DMC02:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2000+550 -x -attach -macro "P=DMC03:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2150+850 -x -attach -macro "P=pxm1:,M1=m1, M2=m2" motor2x.adl &

# Apex motors on the left
medm -dg +0+50  -x -attach -macro "P=DMC01:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=G,M7=I" motor7x.adl &
medm -dg +0+350 -x -attach -macro "P=DMC02:,M1=A,M2=B,M3=C,M4=D,M5=L,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +0+650  -x -attach -macro "P=DMC01:,M=F" motorx.adl &
medm -dg +150+650 -x -attach -macro "P=apx1:,M=m1" motorx.adl &

#medm -dg +2300+650 -x -attach -macro "P=DMC03:,M=A" motorx.adl &
# medm -dg +2150+650 -x -attach -macro "P=pigcs2:,M=m1" motorx.adl &
# medm -dg +2150+650 -x -attach -macro "P=rt:,M1=m1,M2=m2" motor2x.adl &
# medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=ConvertReadbackValueForSampleX" userCalcOut.adl &
# medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=ConvertReadbackValueForSampleY" userCalcOut.adl &
# medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=ConvertDMOV" userCalcOut.adl &
# medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=ConvertThetaposition" userCalcOut.adl &
# medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=ConvertRposition" userCalcOut.adl &
# medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=stopAll" userCalcOut.adl &
# medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=test" userCalcOut.adl &

# medm -dg +50+50 -x -attach -macro "MR1=$HOSTSHORT:MEER:meer0:,MR2=$HOSTSHORT:MEER:meer1:,MR3=$HOSTSHORT:MEER:meer2:" Laminography.adl &
# medm -dg +50+800 -x -attach -macro "P=apx1:,S=scan1,N=1" scan_full.adl &
# medm -dg +600+800 -x -attach -macro "P=apx1:,S=scan2,N=2" scan_full.adl &
