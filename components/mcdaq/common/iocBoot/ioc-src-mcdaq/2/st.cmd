#!../../bin/linux-x86_64/measCompApp

# ========================
# ENVIRONMENT SETTINGS
# ========================
< envPaths

epicsEnvSet(DEV_NAME,   "${HOSTSHORT}:E1608"             )
epicsEnvSet(IOCNAME,    "ioc-src-mcdaq"                 )

epicsEnvSet(IOCDATA,    "/opt/epics/iocData"             )
epicsEnvSet(DUMP_DIR,   "$(IOCDATA)/$(IOCNAME)/iocInfo"  )
epicsEnvSet(DUMP_HDR,   "${IOCNAME}"                     )
epicsEnvSet(TPLT_DIR,   "$(TOP)/templates"               )
epicsEnvSet(IOCSH_PS1,  "${IOCNAME}> "                   )
epicsEnvSet(PREFIX,     "$(DEV_NAME):"                   )

dbLoadDatabase "../../dbd/measCompApp.dbd"
measCompApp_registerRecordDeviceDriver pdbbase

# ========================
# DAQ #1 settings
# ========================
< conf/E1608_1.cfg

# ========================
# DAQ #2 settings
# ========================
< conf/E1608_2.cfg

# ========================
# Miscellaneous
# ========================
< conf/misc.cfg

# ========================
# PRE INITIALIZATION
# ========================
< conf/autosave.cfg

iocInit()

# ========================
# POST INITIALIZATION
# ========================
< conf/post.cfg

