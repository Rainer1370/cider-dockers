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

# PI piezo stage

iocshLoad("PI_GCS3.cmd", "P=apx1:")

# Rtheta stage
< rtheta.iocsh
#< PI_GCS2.cmd
#dbLoadRecords("$(MOTOR)/db/motorUtil.db", "P=pigcs2:")
#dbLoadRecords("../../db/rtheta.db", "P=rt:,R=calcs:,RMOTOR=DMC02:F,THETAMOTOR=pigcs2:m1")

dbLoadRecords("../../db/sourcezoom.db", "P=szoom:,R=calcs:,SourceZ=DMC01:C,SourceY=DMC01:B" )
dbLoadRecords("../../db/sampley.db", "P=samy:,R=calcs:,DetectorY=DMC02:B,SourceY=DMC01:B,THETAMOTOR=pigcs2:m1" )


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
datedo

< post.cfg
dbpf rt:m1.SPMG Stop;
dbpf rt:m2.SPMG Stop;
dbpf rt:m1.SYNC 1;
dbpf rt:m2.SYNC 1;
dbpf rt:m1.SPMG Go;
dbpf rt:m2.SPMG Go;

dbpf DMC02:G.PREM SB4;WT200;
dbpf DMC02:G.POST WT100;CB4;

#activate the forward transforms for samply pseduo motor
dbpf  samy:calcs:ConvertSourceYoffset.OUT "DMC01:B.VAL PP MS"
dbpf  samy:calcs:ConvertDetectorYoffset.OUT "DMC02:B.VAL PP MS"

#activate the forward transforms for samply pseduo motor
dbpf szoom:m1.SYNC 1;
dbpf  szoom:calcs:MoveSourceY.OUT "DMC01:B.VAL PP MS"
dbpf  szoom:calcs:MoveSourceZ.OUT "DMC01:C.VAL PP MS"

#activate R Theta transforms
dbpf rt:calcs:ConvertRposition.OUT "DMC02:F.VAL PP MS"
dbpf rt:calcs:ConvertThetaposition.OUT "pigcs2:m1.VAL PP MS"

# Daily auto-saves
save_restoreSet_periodicDatedBackups(1440)

