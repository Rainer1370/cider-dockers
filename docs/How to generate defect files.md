# How to Generate Defect Files for the Bad Pixel EPICS Plugin
## From a Pixel Map file (shadobox or Ximea)
1. Open a terminal and etner the poetry environment
```shell
poetry shell
```

2. Run the generate_defect_files.sh script with the following information:

   - Serial number of the device 
   - Path to the pixel map file

```commandline
python scripts/generate_defect_files.py pixel_map 2123820683 --pixel_map_path /home/sigray/Downloads/2123820683_calibration_files/2123820683_Pixel_Map
```

This does the following:

- Create a folder with the serial number of the device in CIDER
- Add the Pixel Map file to that folder
- Generate the json defect files (used in EPICS)

## From an image
If you have an image and you want to generate a defect file from it, you can use the 
following steps. Note that this mostly applies to photonic.

1. Open a terminal and activate the poetry environment
```shell
poetry shell
```

2.Generate a defect file with the following information:

- Path to the image
- Path to the output folder in CIDER

```bash
python scripts/generate_defect_files.py image path/to/image path/to/output/folder
```

You'll have to know where CIDER keeps defect files for the device. You can generally
find this by opening the GUI and looking for `defect_files` in Run Files. This should
generally include a serial number. For example, for photonic, the path should be 
`$CIDER_REPO/components/photonic/defect_files/serial_number`.

![defect_folder_in_gui](images/defect_folder_in_gui.png)

## How to add additional bad pixels from an image to an existing defect file
If you already have defect files for a device, you can add additional bad pixels
from an image to the existing defect file.

The command is the same as above, but you need to add the `--add` flag.

```commandline
python scripts/generate_defect_files.py image path/to/image path/to/output/folder --add
```