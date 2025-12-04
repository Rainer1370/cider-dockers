# Linux startup script

< envPaths

# Increase size of buffer for error logging from default 1256
errlogInit(20000)

################################################################################
# Tell EPICS all about the record types, device-support modules, drivers,
# etc. in the software we just loaded (apx1.munch)
dbLoadDatabase("../../dbd/iocapx1Linux.dbd")
iocapx1Linux_registerRecordDeviceDriver(pdbbase)

< common.iocsh
set_requestfile_path("/opt/epics/synApps/iocs/apx1/iocBoot/iocapx1/conf", "")

# Galils
< conf/galil_1.cfg
< conf/galil_2.cfg
< conf/galil_3.cfg
dbLoadRecords("$(MOTOR)/db/motorUtil.db","P=apx1:")
iocshLoad("hybrid_source_zoom.iocsh", "P=szoom:, R=calcs:, SourceZ=DMC01:C, SourceY=DMC01:B")

# PI air bearing stage
< SPiiPlus.cmd

# Fly scan support
< fly_scan.cmd

# PI piezo stage
#< PI_GCS2.cmd

# Meerstetter peltier controllers
# < meer.iocsh

# Keithley thermocouple monitor
#< keithley.cmd

# Dithering related pvs
#< dithering.iocsh

# Filter wheel pvs
#< filter_wheel.iocsh

# Smaract sample stage
#< smaract.cmd

# devIocStats
dbLoadRecords("$(DEVIOCSTATS)/db/iocAdminSoft.db","IOC=apx1")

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

< post.cfg
# Set microstepping to 1/16
dbpf DMC01:SEND_STR_CMD, YAF=16
epicsThreadSleep 1
dbpf DMC02:SEND_STR_CMD, YAC=16
epicsThreadSleep 1
dbpf DMC02:SEND_STR_CMD, YAD=16
epicsThreadSleep 1

# Turn off amplifier to avoid it getting hot; autosave is behaving properly
# and the readback is off, but the motor is hot if we don't do this
dbpf DMC01:G_ON_CMD 0
# Final line is ignored

# Daily auto-saves
save_restoreSet_periodicDatedBackups(1440)

