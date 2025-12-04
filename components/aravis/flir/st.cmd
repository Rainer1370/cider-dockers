< envPaths
errlogInit(20000)

dbLoadDatabase("$(TOP)/dbd/spinnakerApp.dbd")
spinnakerApp_registerRecordDeviceDriver(pdbbase) 

# Use this line for a specific camera by serial number, in this case a BlackFly GigE
epicsEnvSet("CAMERA_ID", "$(CAMERA_ID)")
#epicsEnvSet("CAMERA_ID", "0")

epicsEnvSet("GENICAM_DB_FILE", "$(ADGENICAM)/GenICamApp/Db/$(DETECTOR_NAME).template")

< st.cmd.base

