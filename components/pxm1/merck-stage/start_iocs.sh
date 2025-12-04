# Start pxm1 ioc

cd /opt/epics/synApps/iocs/pxm1/iocBoot/iocpxm1
eval "$PROCSERV_CMD pxm1 $MOTION_TL_PORT ../../bin/linux-x86_64/pxm1 st.cmd"

# Start mcs2 ioc for the rotation stage
cd /opt/epics/synApps/iocs/mcs2/iocBoot/ioc-mx-mcs2
./startup.cmd

# Start tomoscan ioc
cd /opt/epics/synApps/support/tomoscan/iocBoot/iocTomoScan_prisma
eval "$PROCSERV_CMD tomoscan $TOMOSCAN_TL_PORT ./start_IOC"

sleep 10

# Start tomoscan server
timestamp=$(date +%Y-%m-%d)
eval "$PROCSERV --logstamp --timefmt=%T --logfile 'iocInfo/tomoscan_server_${timestamp}.log' --allow --name tomoscan_server $TOMOSCAN_SERVER_TL_PORT ./run_tomoscan_prisma.py"

# Go back to the pxm1 folder
cd /opt/epics/synApps/iocs/pxm1/iocBoot/iocpxm1

# # TODO: Ask Ernesto how to use autosave to configure this
# caput pxm1:m1.DESC "Sample Z"
# caput pxm1:m2.DESC "Sample Y"

/bin/bash
