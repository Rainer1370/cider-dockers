# About
CIDER is a system created to improve the Configuration, Installation, and Deployment of EPICS Repositories on Linux. It allows you to select the components that you want to use for each system and run them. This handles things such as:

- Creating desktop shortcuts for each component
- Creating systemd startup services to start all component dockers
- Installing portainer to manage the components

Older Prismas and their dockers are listed [here](https://docs.google.com/document/d/1l6dsB4wmLSCEv_JGgjRSvyXMfsfwLU_ZXrkBT3UAcvw/edit#heading=h.ko7bsayveqy).

The dage docker runs on Windows, so it will not be converted. Instructions on how to install it
are located [here](https://docs.google.com/document/d/1an0QFQI345fttge8SY6HqBKreVWgfO89D1glPrW634I/edit).

# Table of Contents

[TOC]

---

# Requirements
- Docker
- Docker compose v2.26.1+
- Linux (should work on all but I've run into issues building on Windows)
- A bitbucket app password for the sigraydeployment account
- A /data1 drive mounted on the computer for storing data

# Setup
**Clone this repository into `/opt/epics/dockers`.**

**All commands should be executed from the cider-dockers path.**

The setup for CIDER dockers will set up the following:

- Sync your local environment variables with the dockers'
- Add desktop shortcuts to start or restart the dockers
- Set up automatic startup of the dockers and MEDM on boot

1. Open a terminal and go to the location of this repository
```bash
cd /opt/epics/dockers/cider-dockers
```
2. Create a new branch for the repository
```bash
git checkout -b <machine serial number>
```

3. Create a config file for your machine serial number if it does not exist in the [settings](settings) folder. You can just create a copy of the config file for the most similar machine. Modify it as needed.
3. Make sure your system has a config file in [settings](settings) and autosave files in [saves](saves). If it does
not, ask a controls engineer to make them.

    - You can also reuse another system's autosave values by copying the folder from [saves/machine serial number](saves) and naming it with your serial number.
    - If you are migrating from old dockers in /opt/docker or /opt/Docker_Docs, you'll need to copy the autosave file to the new $IOC_DATA place. You can do so by running the following:

    ```bash
    ./scripts/migrate_autosave.sh
    ```

4. Load in autosave, run the setup, and build the dockers. **The setup will ask you for your bitbucket_app_pasword**, which you can grab from another system.

```bash
./scripts/initialize_system.sh <serial number>
source ~/.bashrc
./scripts/load_autosave.sh -m
```

4. Test that your files are set up with the correct permissions

```bash
./run_test.sh file-permissions
```

6. If all these tests pass and autosave is set up, then you're ready to run the dockers! Build and start everything up using the following command:
```bash
./operate_machine.sh up -d
```

The MEDM windows should show up and the IOCs should be connected.

7. Save the current system's settings by running the following and then committing your changes.
```bash
./scripts/save_settings.sh
```

8. Set up Pycharm

   1. Open PyCharm (CIDER installs it for you)
   12. Add your python interpreter
       13. Click the python interpreter in the bottom right corner of Pycharm > Interpreter settings
           14. ![pycharm_python_interpreter.png](docs/images/pycharm_python_interpreter.png)
       1. Click Add Interpreter > Add Local Interpreter
       2. Click Poetry Environment, Existing Environment, Ok
          3. ![add_python_interpreter_to_pycharm.png](docs/images/add_python_interpreter_to_pycharm.png)
       3. Add Dockerfile.* to the associated file types for Dockerfile
10. Run the CIDER GUI by clicking the play button next to main_window in the top right corner of Pycharm
    11. ![run_cider_gui_from_pycharm.png](docs/images/run_cider_gui_from_pycharm.png)

## Test installation against hardware
You can check that the hardware connections work properly by running the hardware test:

```bash
./run_test.sh hardware
```

Note that some may fail because your system will not have all the components. Make sure your components' tests pass.

If all tests passed, that means everything was setup properly.

---

# Usage

There are two ways to run the dockers:

- Desktop shortcuts
- Portainer (recommended)

The desktop shortcuts will start or restart the docker for that component. Portainer can do the same but also provides a GUI and provides additonal functionality.

Run the Portainer desktop shortcut and click "Containers" in the sidebar.

![Portainer container page](docs/images/portainer_containers.png)

Here, you can pick and choose which containers you want to start, stop, and restart.

# Accessing Autosave or Log Files
Information about the IOCs are saved in the IOC_DATA path. To go there, open a terminal and type:
```bash
xdg-open $IOC_DATA
```

# Useful Tools
## Saving State
To save the current state of your system, including:
- Autosave
- Network configuration

Run the following:
```bash
./scripts/save_settings.sh
```

## Autosave
### Saving
If you want to save the current state of your system's autosave values, use this command.

```bash
./scripts/save_autosave.sh
```

### Loading
Before you load autosave values, you should stop the dockers for it. After loading, they will apply when you start the dockers again.

Note that loading will create a copy of the current autosave files with the current timestamp, in case you want to revert back to it.

To load the autosave values that you saved in the previous section:
```bash
./scripts/load_autosave.sh -m
```

If you want to load only a single component's autosave values, you'll need a timestamp. You can get that from the autosave suffixes in `/opt/epics/iocData/<components>/autosave`.

For example, if you want to load auto_positions.sav_230103-150638 (and all the other .sav files with that timestamp), do this:
```bash
docker stop shadobox
./scripts/load_autosave.sh shadobox 230103-150638
```

## Switching to another machine
The available machines are in [settings](settings) with files ending in `.config`. To switch to any of them:
```bash
. scripts/select_settings.sh <machine serial number>
source ~/.bashrc
```

If you also want to load its autosave files:
```bash
./scripts/load_autosave.sh -m
```

Finally, rebuild your dockers:
```bash
./operate_machine.sh build
./operate_machine.sh up -d
```

# Saving and loading the sigray base image
If you want to do an offline update or installation, you should save the built base image on the current computer.
```bash
./scripts/save_base_image.sh
```

This will generate a tar file in $IOC_DATA. You can copy this to a USB and take it to the computer you want to install it on. Then, you can load the tar file as a docker image.
```bash
./scripts/load_base_image.sh
```

# Making modifications
If you want to make changes to your dockers, the relevant files are in the `selected_settings` folder. This folder contains files that are used by the current system.

| File or Folder  | Description  |
|---|---|
| Build  | Files used to build the docker. Changes here require a rebuild. Some files are actually runtime files.   |
| Runtime | Files used at runtime. Changes here are reflected immediately or require the IOC to be restarted.
| compose.machine.yml | Lists the dockers that are used by this system |
| Docker_env.list | Default environment variables. Changes here require you to run `source ~/.bashrc` for the changes to be reflected. |
| selected_machine.config | Changes here require you to run `source ~/.bashrc` for the changes to be reflected. |

To rebuild and restart a specific docker:
```bash
./operate_machine.sh up -d --build <component>
```

To rebuild and restart all dockers:
```bash
./operate_machine.sh up -d --build
```

# Set Flir IP Address
To set the IP address for a new flir camera:

1. Plug it into the network interface for internet (automatic IPv4)
2. Choose a number between 1-4. This number is the nth flir camera you'll be using on a system. For example, if you have 2 flirs, the number for the first camera should be 1 and the number for the second camera should be 2.
3. Run the following in your poetry environment:

```bash
python -m scripts.set_flir_ip number
```

If there are no errors, it should be set! You can also verify its IP address by leaving it in the automatic IPv4 network interface and checking spinview.

To use the cameras on your system, add its serial number to your selected_machine.config with the correct number (to ensure serial and IP are in sync for debugging purposes.

# Create Installer
To create an installer for CIDER, run the following:

```bash
./scripts/create_cider_installer.sh
```

This will generate a folder with the cider-dockers folder, sigray base image, and a setup script.

To update a computer's version of CIDER, copy this to any location on the computer of your choice, open a terminal in the folder, and run the following:

```bash
./Cider_setup.sh
```