### Machine Configuration Module
The machine configuration module used for three main purposes:

*   [Changing the Current Machine](#markdown-header-changing-machines).
*   [Changing the components of a machine](#markdown-header-adding--removing-components).
*   [Changing the configuration settings of a machine](#markdown-header-modifying-configuration-settings).
*   [Creating a new machine](#markdown-header-creating-a-new-machine)

### Changing Machines:
![machine_selector.png](../images/machine_selector.png)

The machine selector is used for changing the currently selected machine,
and adding or removing components from the currently selected machine.

* Click the _"Select a Machine"_ drop-down menu and select the machine.


### Adding / Removing Components:
![machine_selector_components.png](../images/machine_selector_components.png)

* Click the toggle button for _"View Mode"_ to switch to _"Edit Mode"_.
* Simply `check` any box for a component you want to add, or `uncheck` any box for a
  component you want to remove.
* To modify the components:
    * Click on the components tab in the _"Machine Editor"_ tab. 
        ![machine_editor_tabs.png](../images/machine_editor_tabs.png)
    * Modify any of the components needed.
    * Note: After adding a component, you will need to set any missing environment variables except for special cases like `PXM1_PREFIX`
* To build the component: Navigate to the _"Machine Components"_ page on the left hand side of the program.
  
    ![machine_components_tab.png](../images/machine_components_tab.png)

    * Navigate to the new component and click the _"Build and recreate containers"_ button.
  
    ![build_and_recreate_buttons.png](../images/build_and_recreate_buttons.png)

### Modifying Configuration Settings:
![machine_configuration_editor.png](../images/machine_configuration_editor.png)

The machine editor is used for changing any of the environment variables /
configuration settings for the currently selected machine.

* Click the _"Machine Editor"_ tab. If not already on it.
    ![machine_editor_tabs.png](../images/machine_editor_tabs.png)

* Click the tab with component's name that you want to edit / view the configuration
  settings for.
* Change any of the configuration settings for the selected component.
* Recreate any containers you modified to see you changes in effect.
> Machine Wide Environment Variables will have its own labeled tab.
>
> Note: Single Line Entries will need a _ENTER_ press to save the changes, or clicking off to another setting / page.
>
> Multi Line Entries will need a click off to another setting / page in order to save.

