#!../../bin/linux-x86_64/meer

# ========================
# ENVIRONMENT SETTINGS
# ========================
< envPaths

epicsEnvSet(DEV_NAME               , "${HOSTSHORT}:MEER"                     )
#epicsEnvSet(DEV_NAME              , "MX-4123P:MEER"                         )
epicsEnvSet(IOCNAME                , "ioc-mx-meer-tcp"                       )
epicsEnvSet(MEER_FIRMWARE_VARIATION, "$(MEER_FIRMWARE_VARIATION="5.0.0")"    )

epicsEnvSet(IOCDATA                , "/opt/epics/iocData"                    )
epicsEnvSet(DUMP_DIR               , "$(IOCDATA)/$(IOCNAME)/iocInfo"         )
epicsEnvSet(DUMP_HDR               , "${IOCNAME}"                            )
epicsEnvSet(TPLT_DIR               , "$(TOP)/templates"                      )
epicsEnvSet(IOCSH_PS1              , "${IOCNAME}> "                          )
epicsEnvSet(PREFIX                 , "$(DEV_NAME):"                          )
epicsEnvSet(STREAM_PROTOCOL_PATH   , "${TOP}/protocol"                       )

dbLoadDatabase("../../dbd/iocmeerLinux.dbd")
iocmeerLinux_registerRecordDeviceDriver(pdbbase)

< conf/common.cfg

# ========================
# Meer Configuration
# ========================
iocshLoad("conf/meer.cfg", "MEER_FIRMWARE_VARIATION=$(MEER_FIRMWARE_VARIATION)")

# ========================
# Miscellaneous
# ========================
< conf/misc.cfg

# devIocStats
dbLoadRecords("$(DEVIOCSTATS)/db/iocAdminSoft.db","IOC=$(DEV_NAME)")

# ========================
# PRE INITIALIZATION
# ========================
< conf/autosave.cfg

# ========================
# AFTER INITIALIZATION
# ========================
< conf/post.cfg

# ========================
# INITIALIZATION
# ========================
iocInit
