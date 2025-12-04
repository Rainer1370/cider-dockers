# How to add rtheta to an attomap-310 system
If your machine is an attomap-310, you'll have to make a few changes:

First, add these lines to your system's `st.cmd` before `iocInit`.
```commandline
< rtheta.iocsh
dbLoadRecords("$(TOP)/xrf1App/Db/attomap_310_rtheta_safety.db", "P=rt:,R=calcs:,RMOTOR = DMC01:B,THETAMOTOR=pigcs2:m1")
dbLoadRecords("$(TOP)/xrf1App/Db/attomap_310_rtheta_rotation_corrections.db", "P=rt:,R=calcs:,RMOTOR = DMC01:B,THETAMOTOR=pigcs2:m1")
```

Next, set `MEDM_VARIATION=attomap-310-rtheta` in your system's `.config` file.

Finally, update the hdf5 xml files in qd's MEDM.
- Use hdfattrs_rtheta.xml instead of hdfattrs.xml
- Use sigray_hdf5_layout_rtheta.xml instead of sigray_hdf5_layout.xml