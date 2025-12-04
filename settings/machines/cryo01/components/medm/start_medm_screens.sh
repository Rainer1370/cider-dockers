#!/bin/bash

wmctrl -o 0,0
medm -x -macro "P=BASLER1:, R=cam1:, C=Basler" ADAravis.adl &
medm -x -attach -dg +50+50 -macro "P=CRYO01:SPII:,M=M1" motor_theta.adl &
