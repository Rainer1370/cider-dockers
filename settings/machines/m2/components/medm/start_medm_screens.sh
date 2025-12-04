#!/bin/bash
medm -x -cleanup -dg +5+50 -macro "P=DMC01:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
sleep 1
medm -x -attach -dg +5+300 -macro "P=DMC02:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -x -attach -dg +1700+50 -macro "R=Galil,DMC=DMC01:,IOC=pxm1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,M12=L,M13=M,M14=N,M15=O,M16=P" galil_dmc_ctrl.adl &
medm -x -attach -dg +1700+50 -macro "R=Galil,DMC=DMC02:,IOC=pxm1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,M12=L,M13=M,M14=N,M15=O,M16=P" galil_dmc_ctrl.adl &
medm -x -attach -macro "P=BASLER1:, R=cam1:, C=Basler" ADAravis.adl &
medm -x -attach -macro "P=BASLER2:, R=cam1:, C=Basler" ADAravis.adl &
medm -x -attach -macro "P=BASLER3:, R=cam1:, C=Basler" ADAravis.adl &
medm -x -attach -macro "P=BASLER4:, R=cam1:, C=Basler" ADAravis.adl &
medm -x -attach -dg +1050+0 -macro "P=pxm1:dmm:,Dmm=D1:" Keithley2kDMM_mf.adl &
