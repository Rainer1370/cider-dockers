# Linux startup script

< envPaths

# Increase size of buffer for error logging from default 1256
errlogInit(20000)

################################################################################
# Tell EPICS all about the record types, device-support modules, drivers,
# etc. in the software we just loaded (pxm1.munch)
dbLoadDatabase("../../dbd/iocpxm1Linux.dbd")
iocpxm1Linux_registerRecordDeviceDriver(pdbbase)

epicsEnvSet("GALIL_PREFIX", "$(PXM1_PREFIX="")")
epicsEnvSet("IOCNAME", "$(GALIL_PREFIX)pxm1")
epicsEnvSet("P", "$(IOCNAME):")

< common.iocsh
# dbLoadRecords("Db/centroid.template", "P=$(PXM1_PREFIX)CNTRD:")

# Galils
< conf/galil_1.cfg
< conf/galil_2.cfg
< conf/galil_3.cfg
# < conf/galil_4.cfg
dbLoadRecords("$(MOTOR)/db/motorUtil.db","P=$(P)")
dbLoadRecords("$(TOP)/pxm1App/Db/pxm1.db","P=$(P)")

# PI air bearing stage
< SPiiPlus.cmd

# Fly scan support
< fly_scan.cmd

# PI piezo stage
# < PI_GCS2.cmd

# Meerstetter peltier controllers
#< meer.iocsh

# Keithley thermocouple monitor
# < keithley.cmd

# Dithering related pvs
< dithering.iocsh

# Filter wheel pvs
iocshLoad("filter_wheel.iocsh", "FILT_MTR=$(GALIL_PREFIX)DMC01:G")

# Detector Z Motor
iocshLoad("zDetector.iocsh")

# Configure interface to Sigray Power Supply
# doAfterIocInit("dbpf $(P)srps:CurrentConvFactor, 1000.0")
# < srps.cmd
< srps_updated.cmd
# < gamma.cmd
# < gamma_updated.cmd
# iocshLoad("gamma_updated.cmd", "P=$(PXM1_PREFIX), G=PS1")

# devIocStats
dbLoadRecords("$(DEVIOCSTATS)/db/iocAdminSoft.db","IOC=$(IOCNAME)")

###############################################################################
iocInit
###############################################################################
#Set some motor attributes that do not seem to hold on IOC boot

# write all the PV names to a local file
dbl > dbl-all.txt

# Diagnostic: CA links in all records
dbcar(0,1)

# print the time our boot was finished
date

# Set amps for every motor
dbpf $(GALIL_PREFIX)DMC01:A_AMPGAIN_CMD 3
dbpf $(GALIL_PREFIX)DMC01:B_AMPGAIN_CMD 3
dbpf $(GALIL_PREFIX)DMC01:C_AMPGAIN_CMD 3
dbpf $(GALIL_PREFIX)DMC01:D_AMPGAIN_CMD 3
dbpf $(GALIL_PREFIX)DMC01:E_AMPGAIN_CMD 3
dbpf $(GALIL_PREFIX)DMC01:G_AMPGAIN_CMD 0
dbpf $(GALIL_PREFIX)DMC02:A_AMPGAIN_CMD 3
dbpf $(GALIL_PREFIX)DMC02:B_AMPGAIN_CMD 3
dbpf $(GALIL_PREFIX)DMC02:C_AMPGAIN_CMD 3
dbpf $(GALIL_PREFIX)DMC02:D_AMPGAIN_CMD 3
dbpf $(GALIL_PREFIX)DMC02:E_AMPGAIN_CMD 3

# Ensure brakes are always ON (power is OFF) so motors don't fall
dbpf $(GALIL_PREFIX)DMC02:Galil0Bo10_CMD Off
dbpf $(GALIL_PREFIX)DMC02:Galil0Bo11_CMD Off

dbgf $(GALIL_PREFIX)DMC01:G.POST

# Set microstepping to 1/16
epicsThreadSleep 5
dbpf DMC01:SEND_STR_CMD, YAD=16
epicsThreadSleep 1
dbpf DMC01:SEND_STR_CMD, YAF=16
epicsThreadSleep 1
dbpf DMC01:SEND_STR_CMD, YAG=16
epicsThreadSleep 1
dbpf DMC02:SEND_STR_CMD, YAC=16
epicsThreadSleep 1
dbpf DMC03:SEND_STR_CMD, YAA=16
epicsThreadSleep 1


# Daily auto-saves
save_restoreSet_periodicDatedBackups(1440)

