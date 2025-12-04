< envPaths
errlogInit(20000)

dbLoadDatabase("$(TOP)/dbd/ADAravisApp.dbd")
ADAravisApp_registerRecordDeviceDriver(pdbbase)

# Name of camera as reported by arv-tool
#epicsEnvSet("CAMERA_NAME", ${DETECTOR_IP})
epicsEnvSet("CAMERA_NAME", ${DETECTOR_IP})

# The maximum image width; used for row profiles in the NDPluginStats plugin
epicsEnvSet("XSIZE", "4096")

# The maximum image height; used for column profiles in the NDPluginStats plugin
epicsEnvSet("YSIZE", "4096")

# Define NELEMENTS to be enough for a 2464x2056x3 (color) image
epicsEnvSet("NELEMENTS", "50331648")

# Enable register caching
epicsEnvSet("ENABLE_CACHING", "1")

# The database file
epicsEnvSet("GENICAM_DB_FILE", "$(ADGENICAM)/GenICamApp/Db/${DETECTOR_NAME}.template")

dbLoadRecords("$(TOP)/../../aravisApp/Db/camera_properties.db", "P=$(IOC_PREFIX):,R=cam1:,SRC_SAM_MTR=$(SRC_SAM_MTR),SAM_DET_MTR=$(SAM_DET_MTR), FOCUS_X=$(FOCUS_X), FLAT_PANEL_X=$(FLAT_PANEL_X)")
# Make software trigger automatically
dbLoadRecords("$(TOP)/../../aravisApp/Db/scan_patch.db", "P=$(IOC_PREFIX):,R=cam1:")

< st.cmd.base
< post.cfg
