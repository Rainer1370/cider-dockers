<style>
.highlight {
    background-color: rgba(66, 206, 245, 0.15);
}
</style>

# How to Manage Saved Settings

---

### This Document goes over how to use the Manage Saved Settings Module in the GUI.

#### The Module is split up into three sections
See their respective sections for more information.

*  [Saving and Loading Settings](#markdown-header-saving-and-loading-settings)
    *  [Inputs](#markdown-header-inputs-all-settings)
    *  [Preview Screen](#markdown-header-preview-screen-save-load-settings)
* [Saving Autosave](#markdown-header-saving)
    *  [Inputs](#markdown-header-inputs-saving)
    *  [Preview Screen](#markdown-header-preview-screen-saving)
* [Loading Autosave](#markdown-header-loading)
    *  [Inputs](#markdown-header-inputs-loading)
    *  [Preview Screen](#markdown-header-preview-screen-loading)

---
## Saving and Loading Settings
![CIDER_SAVE_LOAD_SETTINGS](../images/cider_save_load_setting_widget.png)

This widget is used to set the save and load settings for a machine. These settings are the OS version, IP address, and current USB Rules.

### Inputs (All Settings)
![CIDER_SAVE_LOAD_SETTINGS_INPUTS](../images/cider_save_load_setting_widget_input.png)

* **OS Version:** The OS version of the machine.
    * This will determine whether to save the **current OS version / information** that the machine is running.
* **IP Address:** The IP address of the machine.
    * This will determine whether to save **IP address** that the machine is running on.
* **USB Rules:** The USB rules of the machine.
    * This will determine whether to save the current USB rules that the machine is running on.
* **All Autosave files in machine:** Save / Load all the currently used auto-save files for the machine.
    * This will determine whether to save / load all the **currently used auto-save files** for the machine, into the selected machine when saving. When Loading this will load all the auto-save files from the selected machine into the currently used settings.

![CIDER_SAVE_LOAD_BUTTONS](../images/cider_save_load_setting_widget_save_button.png)

* **Save Button:** The button to save the settings.
    * This will save the settings that you have selected.
* **Load Button:** The button to load the settings.
    * This will load the settings that you have selected.

> **Note:** When OS Version, IP Address, or USB Rules are selected the _'Load'_ button will be disabled until all three are 
> unselected. This is due to them not being able to be loaded.

### Preview Screen (All Settings)
![CIDER_SAVE_LOAD_PREVIEW](../images/cider_autosave_preview_box.png)

This will show all the currently used auto-save files that will be loaded when either
the save or load button is clicked. You can activate the search box via the keybind
`Ctrl + F` to search for specific text in the file, pressing `Enter` or clicking on the 
arrow buttons will control which way you search either behind the current cursor
placement or after.

> **Note:** When that the Preview will always show the preview for saving. I.E for loading you would the order would be right to left as the source would be overwritten by the machine auto-save files. Saving would be left to right as the machine auto-save files would be overwritten by the source's auto-save files.  

---
## Saving

### Inputs (Saving)
![CIDER_INPUTS](../images/cider_autosave_save_inputs.png)

#### A machine's config file must exist and be set-up properly for the machines to show up in the 'Source' or 'Machine to save to' dropdowns

* **Source:** The source directory that you want to save. 
    * The source `Currently Used Settings` means that the saves will come from your local machine rather than the **CIDER** repo.
    * Selecting a source other than `Currently Used Settings` means that you will be saving the saves from that machine in the **CIDER** repository.
* **Machine to save to:** The machines that can be saved to.
    * The machine in the **CIDER** repository that you want the source's saves to end up.
    > The machine selected in this dropdown on start-up is your currently selected machine.

* **Components:** The components that can be saved between the `Source` and `Machine to save to`.
    * This dropdown lists all the components that are common between the `Source` and `Machine to save to`.
    * When selecting `All Components` this will save all the components that are listed in the drop-down.
        * When selecting something else this will only save that component to the `Machine to save to`.

* **Autosave Files:** The valid autosave files able to be saved to the `Machine to save to`.
    * The files that when checked will be saved to your chosen machine.
    > When `All Components` is selected this will be empty and all valid save files will be saved to your chosen machine.

* **Save Button:** The button to start saving.
    * This button will save the selected components and files.

### Preview Screen (Saving)

![CIDER_PREVIEW](../images/cider_autosave_preview_box.png)

This will show all the currently used auto-save files that will be loaded when either
the save or load button is clicked. You can activate the search box via the keybind
`Ctrl + F` to search for specific text in the file, pressing `Enter` or clicking on the 
arrow buttons will control which way you search either behind the current cursor
placement or after.

---

## Loading

### Inputs (Loading)
![CIDER_LOAD_INPUTS](../images/cider_autosave_load_inputs.png)

#### A machine's config file must exist and be set-up properly for the machines to show up in the 'Source' or 'Machine to save to' dropdowns

* **Source:** The source directory that you want to take save files from.
  * The source `Currently Used Settings` represents loading save files from your local machine.
  * Selecting a source other than `Currently Used Settings` mean that you will load the selected source machine's autosave files into your local machine.
* **Components:** The component(s) that you want to load.
  * This dropdown lists all components that both your local machine and the **source machine** share in common.
  * When Selecting `All Components` this means that you are loading all the components in the 
    * Selecting a different component represents loading autosave files from just that component only.
  > Note: When Using `All Components` only the **Current Save** is available as a time stamp.
* **Time Stamp:** The date you want to load a certain Autosave file from.
  * When a **Source** has back up autosave files then a timestamps will be displayed in this drop down.
  * Selecting `Current Save` as a time stamp means that you are loading the **most recent/currently used** autosave file for that source machine.
    * Selecting other than `Current Save` means that you are loading autosave files from that specific date.
* **Autosave Files:** The files you want to load for a component. 
  * There will be a grid of autosave filenames that you can pick from to load.
    * Checking a autosave file means that you will be loading that file.
    * Unchecking an autosave file means that you will be **excluding** that file from the load operation.
  > When using `All Components` you will be saving all the files from each component.
* **Load Button:** The button to start loading.
  * After choosing all your desired options from the above inputs you can click this to load the autosave files you have picked out.

### Preview Screen (Loading)

![CIDER_PREVIEW](../images/cider_autosave_preview_box.png)

This will show all the currently used auto-save files that will be loaded when either
the save or load button is clicked. You can activate the search box via the keybind
`Ctrl + F` to search for specific text in the file, pressing `Enter` or clicking on the 
arrow buttons will control which way you search either behind the current cursor
placement or after.