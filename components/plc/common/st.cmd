#!../../bin/linux-x86_64/plc

< envPaths

# Increase size of buffer for error logging from default 1256
errlogInit(20000)

################################################################################
# Tell EPICS all about the record types, device-support modules, drivers,

dbLoadDatabase("../../dbd/plc.dbd")
plc_registerRecordDeviceDriver(pdbbase)

#< common.iocsh
#set_requestfile_path("/opt/epics/synApps/iocs/plc/iocBoot/iocplc/, "")

# PLC
drvEtherIP_init()

drvEtherIP_define_PLC("$(HOSTSHORT)", "$(PLC_IP=10.0.0.50)", 0)

dbLoadRecords("/opt/epics/synApps/iocs/plc/db/plc.db","P=$(HOSTSHORT):PLC:,PLC=$(HOSTSHORT)")

iocInit()
