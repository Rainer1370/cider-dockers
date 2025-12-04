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
< conf/galil_4.cfg
dbLoadRecords("$(MOTOR)/db/motorUtil.db","P=$(P)")
dbLoadRecords("$(TOP)/pxm1App/Db/pxm1.db","P=$(P)")

# PI air bearing stage
< SPiiPlus.cmd

# Fly scan support
< fly_scan.cmd

# PI piezo stage
#< PI_GCS2.cmd

# Meerstetter peltier controllers
# < meer.iocsh
# epicsEnvSet("MEER_NAME", "meer0")
# epicsEnvSet("MEER_PORT", "MEER0")
# < meer_usb.iocsh

# epicsEnvSet("MEER_NAME", "meer1")
# epicsEnvSet("MEER_PORT", "MEER1")
# < meer_usb.iocsh

# epicsEnvSet("MEER_NAME", "meer2")
# epicsEnvSet("MEER_PORT", "MEER2")
# < meer_usb.iocsh

# Keithley thermocouple monitor
#< keithley.cmd

# Dithering related pvs
#< dithering.iocsh

# Filter wheel pvs
# iocshLoad("filter_wheel.iocsh", "FILT_MTR=$(GALIL_PREFIX)DMC01:C")

# Virtual Z motor support
# iocshLoad("zDetector.iocsh")

# Configure interface to Sigray Power Supply
# This gamma power supply passes current in uA units; must be called before srps.cmd
doAfterIocInit("dbpf $(P)srps:CurrentConvFactor, 1.0")
< srps.cmd

# devIocStats
dbLoadRecords("$(DEVIOCSTATS)/db/iocAdminSoft.db","IOC=$(IOCNAME)")

# Fly scan support
< fly_scan.cmd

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

# Amp gain
dbpf $(GALIL_PREFIX)DMC01:A_AMPGAIN_CMD 3
dbpf $(GALIL_PREFIX)DMC02:A_AMPGAIN_CMD 3

# Ensure brakes are always ON (power is OFF) so motors don't fall
dbpf $(GALIL_PREFIX)DMC02:Galil0Bo10_CMD Off
dbpf $(GALIL_PREFIX)DMC02:Galil0Bo11_CMD Off

dbgf $(GALIL_PREFIX)DMC01:G.POST

# Set microstepping to 1/16
dbpf DMC01:SEND_STR_CMD, YAD=16
epicsThreadSleep 1
dbpf DMC02:SEND_STR_CMD, YAC=16
epicsThreadSleep 1



# Daily auto-saves
save_restoreSet_periodicDatedBackups(1440)

