# How to add more Tucsen cameras to CIDER
By default, the Tucsen docker will only communicate to one Tucsen camera. If you want to connect and control more,
you'll have to do the following in the `settings/selected_machine.config` file.

- In `selected_machine.config`, add the following:
  - Set `NUM_TUCSENS` to the number of cameras you want to connect to. 4 is the max
  - Add `$LINUX_IP:$TUCSENX_PORT` to the `EPICS_CA_ADDR_LIST` variable, where X is the camera number. For example,
      adding a second camera means you should add `$LINUX_IP:$TUCSEN2_PORT`
- If you have a main MEDM screen like `Prisma.adl` or `Laminography.adl`, add X number of tucsens to the Detector
    dropdown

After you've done this, you can recreate the Tucsen docker, and it should connect to the new cameras.