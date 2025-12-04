# How to use 'Generate USB Rules'

---

### This documentation will guide you on how to use the CIDER USB rule generation tab

For a simple walkthrough reference: [Normal Workflow](#normal-usage) for this topic
---
## Inputs:

![CIDER inputs](../images/cider_usb_inputs.png)

#### There are three inputs that USB rule generation takes in:
#### Input List:
* **Rule Filename:** The name of the `.rules` file that will be created. There is no
   need to append `.rules` to the end of your wanted filename.
* **USB Port:** The found USB devices on your system which will vary depending on your
   system's hardware. Select the USB device that you want to make a rule for,
   information
   on the USB device selected is found in the [**USB information panel**](#preview).
    * <span style='background-color: rgba(66, 206, 245, 0.15);'>**This only detects usb
    devices under the subsystems <ins>_tty_ or _usb_</ins>.**</span>
* **USB Alias:** An **OPTIONAL** argument that is only needed when you want to create a
   Symbolic Link in the `/dev` directory.
    * <span style='background-color: rgba(66, 206, 245, 0.15);'>**If you do not wish to
   create an alias than leave this field blank.**</span>
* **Do not generate file checkbox:** A checkbox that doesn't generate any `.rule` files
   or symbolic links, this is purely a test functionality for you to see the rules in
   the [**Output Box**](#output-box).
* **Run:** This button will take all your inputs and generate a rule for the device
   selected, with the filename you've given and a symbolic link to the alias that you
   have or have not given. _(when 'Do not generate file is **not** checked')_.
---

## Preview:

![preview_box](../images/cider_usb_preview_box.png)

#### &nbsp;&nbsp;&nbsp;&nbsp;This box holds all the relevant information from the USB device that is currently selected.

### Box contents:

#### &nbsp;&nbsp;&nbsp;&nbsp;Any non-filled fields signify that fields data was not found.

* **Dev Name:** The path of the USB device under the `/dev` directory.
* **Dev Path:** The path to the USB device under the `/device` directory.
* **ID Serial:** The Serial of the given USB.
* **Model ID:** The Model ID of the given USB.
* **Model ID Database:** The Model ID which has been looked up through a database and returns a
   more meaningful identification of the device.
* **Subsystem:** The subsystem that the USB device runs on. This changes depending on
   the device selected.
    * **<span style='background-color: rgba(66, 206, 245, 0.15);'>This program only detects
  the subsystems **<ins>_tty or usb_.</ins>**</span>**
* **Symbolic Link:** This will show any symbolic links found that USB has in the `/dev`
   directory. Multiple symbolic links are separated by a `,`.
* **Vendor ID:** The Vendor ID of the given USB device.
---

## Output Box:
![usb_output](../images/cider_usb_output.png)
#### This box holds the output of the rule generation process after you click the [Run button](#inputs).
> The box will hold various amounts of information, including a copy of the rules it generated and any errors that it had along the process.

---

[//]: # (Don't know why this doesn't with a normal header so I had to use html)
<h2 id='normal-usage'>Normal Usage / Workflow</h2>
![CIDER base view](../images/cider_usb_rule_generation.png)

> If you **do not want to make a rules file** but just test the rules generation process, then check the [**Do not generate file**](#inputs) box and follow the steps below.

* Select a USB device from the dropdown.
    * Review the [**USB Preview**](#preview) and check that the device is correct
* Enter a name for the generated rule file in the [**Rules File Name**](#inputs) box.
* Enter an alias in the [**Alias**](#inputs) box, **if you don't want an alias/symbolic link then leave this box empty.**
* Click run you will be **prompted to input your password** to authorize this process.
* Review the [**Output Box**](#output-box) to see a copy of the rules generated and any errors that were encountered.
