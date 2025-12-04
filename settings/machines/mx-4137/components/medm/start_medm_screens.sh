#!/bin/bash
export HOSTSHORT="$HOSTSHORT:"

medm -cleanup -dg +200+50 -x -attach -macro "R=Galil,DMC=DMC01:,IOC=xcl1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,M12=L,M13=M,M14=N,M15=O,M16=P" galil_dmc_ctrl.adl &
medm -cleanup -dg +700+50 -x -attach -macro "R=Galil,DMC=DMC02:,IOC=xcl1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,M12=L,M13=M,M14=N,M15=O,M16=P" galil_dmc_ctrl.adl &
sleep 1
medm -dg +2000+50 -x -attach -macro "P=DMC01:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2000+300 -x -attach -macro "P=DMC02:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2000+550 -x -attach -macro "P=DMC03:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -dg +2150+850 -x -attach -macro "P=pxm1:,M1=m1, M2=m2" motor2x.adl &

medm -dg +500+800 -x -attach -macro "MR=${HOSTSHORT}MEER, MR1=${HOSTSHORT}MEER:meer0:, MR2=${HOSTSHORT}MEER:meer1:, MR3=${HOSTSHORT}MEER:meer2:" Prisma.adl &
#medm -x -attach -macro "P=${HOSTSHORT}E1608:1:, Ai=Ai, Ao=Ao, Bd=Bd, Bo=Bo, Ct=Counter, Li=Li, Lo=Lo, Tg=Trig, Wd=WaveDig" mcdaq/E1608_module.adl &
medm -x -attach -macro "P=${HOSTSHORT}ETC:, Bd=Bd, Bi=Bi, Bo=Bo, Ct=Counter, Li=Li, Lo=Lo, Ti=Ti" mcdaq/ETC_module.adl &
