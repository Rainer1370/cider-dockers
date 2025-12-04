# Linux startup script

< envPaths

# Increase size of buffer for error logging from default 1256
errlogInit(20000)

################################################################################
# Tell EPICS all about the record types, device-support modules, drivers,
# etc. in the software we just loaded (xrf1.munch)
dbLoadDatabase("../../dbd/iocxrf1Linux.dbd")
iocxrf1Linux_registerRecordDeviceDriver(pdbbase)

< common.iocsh

#Galil
#epicsEnvSet("GALILIP","192.168.2.37")
epicsEnvSet("GALILIP","10.0.0.10")
epicsEnvSet("GALILCONT","Galil1")
epicsEnvSet("GALILPORT","DMC01")
< galil.cmd

#Galil
#epicsEnvSet("GALILIP","192.168.2.38")
epicsEnvSet("GALILIP","10.0.0.11")
epicsEnvSet("GALILCONT","Galil2")
epicsEnvSet("GALILPORT","DMC02")
< galil.cmd

# < rtheta.iocsh
# dbLoadRecords("$(TOP)/xrf1App/Db/attomap_310_rtheta_safety.db", "P=rt:,R=calcs:,RMOTOR = DMC01:B,THETAMOTOR=pigcs2:m1")
# dbLoadRecords("$(TOP)/xrf1App/Db/attomap_310_rtheta_rotation_corrections.db", "P=rt:,R=calcs:,RMOTOR = DMC01:B,THETAMOTOR=pigcs2:m1")

# All stop
dbLoadRecords("$(MOTOR)/db/motorUtil.db", "P=xrf1:")
# devIocStats
dbLoadRecords("$(DEVIOCSTATS)/db/iocAdminSoft.db","IOC=xrf1")


dbLoadRecords("$(CALC)/calcApp/Db/userStringSeqs10.db","P=scanseq:")


< srps.iocsh

#Load Optics databases
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=currentoptic:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic1:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic2:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic3:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic4:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic5:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic6:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic7:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic8:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic9:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic10:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic11:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic12:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic13:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic14:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic15:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic16:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic17:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic18:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic19:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=optic20:")

dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=currentfilter:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=filter1:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=filter2:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=filter3:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=filter4:")
dbLoadRecords("$(TOP)/xrf1App/Db/Optics.db", "P=xrf1:,R=filter5:")

#load Camera offsets
dbLoadRecords("$(TOP)/xrf1App/Db/camera.db", "P=xrf1:")
dbLoadRecords("$(TOP)/xrf1App/Db/attomap_310_base_safety_brake_board.db", "P=xrf1:")

< pseudoMotor.iocsh



###############################################################################
iocInit
###############################################################################

# write all the PV names to a local file
dbl > dbl-all.txt

# Diagnostic: CA links in all records
dbcar(0,1)

# print the time our boot was finished
date


epicsThreadSleep 10

dbpf DMC01:SEND_STR_CMD, YAA=4
epicsThreadSleep 1
dbpf DMC01:SEND_STR_CMD, YAB=4
epicsThreadSleep 1

dbpf xrf1:PM1.MRES, .002
dbpf xrf1:PM1.ERES, .002
dbpf xrf1:PM1.RRES, 1.0
dbpf xrf1:PM1.RDBD, .002


dbpf DMC01:A.SYNC, 1
dbpf DMC01:B.SYNC, 1
dbpf DMC01:C.SYNC, 1
dbpf DMC01:D.SYNC, 1
dbpf DMC01:E.SYNC, 1
dbpf DMC01:F.SYNC, 1
dbpf DMC01:G.SYNC, 1
dbpf DMC01:H.SYNC, 1
dbpf DMC02:A.SYNC, 1
dbpf DMC02:B.SYNC, 1
dbpf DMC02:C.SYNC, 1
dbpf DMC02:D.SYNC, 1
dbpf DMC02:E.SYNC, 1
dbpf DMC02:F.SYNC, 1
dbpf DMC02:G.SYNC, 1
dbpf DMC02:H.SYNC, 1
dbpf xrf1:PM1.SYNC, 1
dbpf xrf1:PM1.HLM, 200
dbpf xrf1:PM1.LLM, -200

epicsThreadSleep 1

dbpf xrf1:numoptics $(NUM_OPTICS)
dbpf xrf1:sourcezdirection $(SOURCE_Z_DIRECTION)
seq &filtertracker
seq &opticstracker
seq &pseudoMotors

dbpf scanseq:userStringSeq1EnableCalc.VAL 1
dbpf scanseq:userStringSeq2EnableCalc.VAL 1
dbpf scanseq:userStringSeq3EnableCalc.VAL 1
dbpf scanseq:userStringSeq4EnableCalc.VAL 1
dbpf scanseq:userStringSeq5EnableCalc.VAL 1
dbpf scanseq:userStringSeq6EnableCalc.VAL 1
dbpf scanseq:userStringSeq7EnableCalc.VAL 1
dbpf scanseq:userStringSeq8EnableCalc.VAL 1
dbpf scanseq:userStringSeq9EnableCalc.VAL 1
# Fixes fly scan delay issue for xspress3-2-7 by not moving until acquire actually happens?
dbpf xrf1:userCalcOut1EnableCalc 1

dbpf DMC01:B.VELO, 10

epicsThreadSleep 1

dbpf DMC01:C_AMPGAIN_CMD Three
dbgf DMC01:C_AMPGAIN_STATUS
dbpf DMC01:D_AMPGAIN_CMD Three
dbgf DMC01:D_AMPGAIN_STATUS

# Daily auto-saves
save_restoreSet_periodicDatedBackups(1440)

