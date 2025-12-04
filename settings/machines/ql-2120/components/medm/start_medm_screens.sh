#!/bin/sh 
medm -attach -x -dg +500+50 -attach -macro "P=DMC01:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
sleep 1
medm -attach -x -dg +500+300 -attach -macro "P=DMC02:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
# medm -attach -x -dg +500+550 -attach -macro "P=DMC03:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" motor8x.adl &
medm -attach -x -dg +1700+50 -attach -macro "R=Galil,DMC=DMC01:,IOC=ql1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" galil_dmc_ctrl.adl &
medm -attach -x -dg +2100+50 -attach -macro "R=Galil,DMC=DMC02:,IOC=ql1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" galil_dmc_ctrl.adl &
# medm -attach -x -dg +2100+50 -attach -macro "R=Galil,DMC=DMC03:,IOC=ql1:,M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H" galil_dmc_ctrl.adl &
# medm -attach -x -dg +1500+50 -macro "P=scanseq:" userStringSeqs10.adl &
# medm -x -attach -macro 'P=ql1:, C=userCalcOut1, N=1' userCalcOut.adl &
#medm -x -attach -macro 'P=rnd1:, C=userCalcOut2, N=2' userCalcOut.adl &
# medm -x -dg +500+0 -macro "P=XSPRESS3-EXAMPLE:, R=det1:,PORT=XSP3" ADBase.adl &
medm -attach -x -dg +500+600 -macro "P=XSPRESS3-EXAMPLE, R=det1:,CHAN=1" xspress3_4chan.adl &
# medm -attach -x -dg +1000+600 -macro "P=XSPRESS3-EXAMPLE, CHAN=1" xspress3_mcarois.adl &
# medm -attach -x -macro "P=ql1:" userArrayCalcs10.adl &
