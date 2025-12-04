# This script creates an object of type TomoScanPrisma for doing tomography scans on Sigray Prisma XRM
# To run this script type the following:
#     python -i start_tomoscan_prisma.py
# The -i is needed to keep Python running, otherwise it will create the object and exit
import time

import epics

m1 = epics.PV("pxm1:m1.VAL")
cnt = 0
while not m1.connected:
    print("pxm1:m1 is connected? {:}\t{:d} seconds".format(m1.connected, cnt))
    time.sleep(1)
    cnt += 1

from tomoscan.tomoscan_prisma import TomoScanPrisma

ts = TomoScanPrisma(
    [
        "../../tomoScanApp/Db/tomoScan_settings.req",
        "../../tomoScanApp/Db/tomoScan_prisma_settings.req",
    ],
    {"$(P)": "pxm1:", "$(R)": "TomoScan:"},
)
