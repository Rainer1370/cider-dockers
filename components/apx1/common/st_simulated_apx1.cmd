# The is the ASYN example for communication to 4 simulated motors
# "#!" marks lines that can be uncommented.

< envPaths

dbLoadDatabase("$(TOP)/dbd/motorSim.dbd")
motorSim_registerRecordDeviceDriver(pdbbase)

# Use a local configuration if axes need individual customization
< motorSim.cmd
# Use a default, 8-axis configuration if axes can start with identical settings
#!< motorSim.iocsh

# Add simulated apx1 SpiiPlus
dbLoadRecords("/opt/epics/synApps/iocs/apx1/apx1App/Db/SPiiDrive_Simulated.db", "P=IOC:, R=spii:, PORT=SPiiPlus, SCAN=8")
iocInit

## motorUtil (allstop & alldone)
motorUtilInit("IOC:")

# Boot complete
date
