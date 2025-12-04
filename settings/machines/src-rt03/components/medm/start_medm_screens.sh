#!/bin/sh
export HOSTSHORT="$HOSTSHORT:"

# Medm screens
medm -x -cleanup -macro 'P=TUCSEN1:, R=cam1:' Tucsen.adl &
# Wait for the first screen to initialize so the other screens can attach to it, preventing multiple medm main windows
sleep 1
medm -dg +200+50 -x -attach -macro "R=Galil,DMC=${HOSTSHORT}DMC01:,IOC=$HOSTSHORT,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,M12=L,M13=M,M14=N,M15=O,M16=P" galil_dmc_ctrl.adl &
medm -dg +2000+50 -x -attach -macro "P=${HOSTSHORT}DMC01:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &

medm -x -attach -noMsg -macro "P=${HOSTSHORT}E1608:1:,Ai=Ai,Ao=Ao,Bi=Bi,Bo=Bo,Li=Li,Lo=Lo,Bd=Bd,Ct=Counter,Wd=WaveDig,Tg=Trig" mcdaq/E1608_module.adl &
medm -x -attach -noMsg -macro "P=${HOSTSHORT}PS1, R=HV, R1=G1, R2=G2, R3=G3,R4=F, R13=G1G3, R2F=G2F" gamma_black_updated.adl &

# PYDM screens
./pydm/launch_motion_screens.sh $HOSTSHORT pxm1 1
medm -x -attach -macro "P=${HOSTSHORT}E1608:, Ai=Ai, Ao=Ao, Bd=Bd, Bo=Bo, Ct=Counter, Li=Li, Lo=Lo, Tg=Trig, Wd=WaveDig" mcdaq/E1608_module.adl &
medm -x -attach -macro "P=${HOSTSHORT}ETC:, Bd=Bd, Bi=Bi, Bo=Bo, Ct=Counter, Li=Li, Lo=Lo, Ti=Ti" mcdaq/ETC_module.adl &
