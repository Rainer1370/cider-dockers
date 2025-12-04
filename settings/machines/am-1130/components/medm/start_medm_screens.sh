#!/bin/sh 
medm -attach -x -dg +500+50 -attach -macro "P=DMC01:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
sleep 1
medm -attach -x -dg +500+300 -attach -macro "P=DMC02:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -attach -x -dg +1700+50 -attach -macro "R=Galil,DMC=DMC01:,IOC=xrf1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" galil_dmc_ctrl.adl &
medm -attach -x -dg +2100+50 -attach -macro "R=Galil2,DMC=DMC02:,IOC=xrf1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" galil_dmc_ctrl.adl &
medm -attach -x -dg +1500+50 -macro "P=scanseq:" userStringSeqs10.adl &
#medm -x -attach -macro "P=xrf1:,M=PM1" motorx.adl &
#medm -x -attach -macro "P=rnd1:,M1=m2,M2=m3,M3=m4,M4=m5,M5=m6,M6=m7,M7=m8,M8=m9, M9=m10" motor9x.adl &
#medm -x -attach -macro 'P=TUCSEN1:, R=cam1:' ADBase.adl &
medm -x -attach -macro 'P=xrf1:, C=userCalcOut1, N=1' userCalcOut.adl &
#medm -x -attach -macro 'P=rnd1:, C=userCalcOut2, N=2' userCalcOut.adl &
# medm -x -dg +500+0 -macro "P=XSPRESS3-EXAMPLE:, R=det1:,PORT=XSP3" ADBase.adl &
medm -attach -x -dg +500+600 -macro "P=XSPRESS3-EXAMPLE, R=det1:,CHAN=1" xspress3_4chan.adl &
medm -attach -x -dg +1000+600 -macro "P=XSPRESS3-EXAMPLE, CHAN=1" xspress3_mcarois.adl &
medm -dg +2150+650 -x -attach -macro "P=pigcs2:,M=m1" motorx.adl &
medm -dg +2150+650 -x -attach -macro "P=rt:,M1=m1,M2=m2" motor2x.adl &
medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=ConvertReadbackValueForSampleX" userCalcOut.adl &
medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=ConvertReadbackValueForSampleY" userCalcOut.adl &
medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=ConvertDMOV" userCalcOut.adl &
medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=ConvertDMOV2" userCalcOut.adl &
medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=ConvertThetaposition" userCalcOut.adl &
medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=ConvertRposition" userCalcOut.adl &
medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=stopAll" userCalcOut.adl &
medm -dg +2150+650 -x -attach -macro "P=rt:calcs:,C=test" userCalcOut.adl &
