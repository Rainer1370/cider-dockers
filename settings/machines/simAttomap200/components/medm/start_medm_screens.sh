#!/bin/sh 
medm -x -attach -macro "P=DMC01:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
sleep 1
medm -x -attach -macro "R=Galil,DMC=DMC01:,IOC=xrf1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" galil_dmc_ctrl.adl &

medm -x -attach -macro "P=DMC02:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -x -attach -macro "R=Galil,DMC=DMC02:,IOC=xrf1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" galil_dmc_ctrl.adl &

medm -x -attach -macro "P=xrf1:,M=PM1" motorx.adl &

#medm -x -attach -macro "P=rnd1:,M1=m2,M2=m3,M3=m4,M4=m5,M5=m6,M6=m7,M7=m8,M8=m9, M9=m10" motor9x.adl &
#medm -x -attach -macro 'P=TUCSEN1:, R=cam1:' ADBase.adl &

medm -x -attach -macro "P=XSPRESS3-EXAMPLE:, R=det1:,PORT=XSP3" ADBase.adl &
medm -x -attach -macro "P=XSPRESS3-EXAMPLE, R=det1:,CHAN=1" xspress3_4chan.adl &

medm -x -attach -macro 'P=xrf1:, C=userCalcOut1, N=1' userCalcOut.adl &
#medm -x -attach -macro 'P=rnd1:, C=userCalcOut2, N=2' userCalcOut.adl &

medm -x -attach -macro "P=scanseq:" -dg +1050+0 userStringSeqs10.adl &
medm -x -attach -macro "P=xrf1:" userArrayCalcs10.adl &
medm -x -attach -macro "P=LabJackT7_1:" LabJack_T7.adl &
