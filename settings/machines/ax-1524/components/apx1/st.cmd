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
#< conf/galil_3.cfg
dbLoadRecords("$(MOTOR)/db/motorUtil.db","P=apx1:")

# PI air bearing stage
< SPiiPlus.cmd

# Fly scan support
< fly_scan.cmd

# PI piezo stage
< PI_GCS2.cmd

# Rtheta stage
dbLoadRecords("$(MOTOR)/db/motorUtil.db", "P=pigcs2:")
dbLoadRecords("../../db/rtheta.db", "P=rt:,R=calcs:,RMOTOR=DMC02:F,THETAMOTOR=pigcs2:m1")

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


# Daily auto-saves
save_restoreSet_periodicDatedBackups(1440)

