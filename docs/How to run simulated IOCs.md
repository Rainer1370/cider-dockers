# How to run simulated IOCs
We have simulated versions of some of the IOCs. They are currently a bit rough and may have some 
missing PVs. Note that running the simulated version of an IOC will prevent its real counterpart
from running.

To run the simulated apx1 or shadobox:

1. Update your `selected_machine.config` with the simulated IOC you want to run
     - Add `START_SIMMOT=true` for apx1
     - Add `START_SIMDET=true` for shadobox
     - Add `START_SIM_QD=true` for qd
     - For xrf1, you'll need to use specific autosave files to simulate fly scans, so do the following:
       - `./scripts/select_settings.sh simAttomap200`
       - `./scripts/load_autosave.sh -m`
2. Update your environment with `source ~/.bashrc`
3. Recreate the dockers

## Caveats
There are a few things to note with the simulated IOCs.

- apx1
    - Uses the same PV names as the original apx1
    - Uses apx1’s autosave files (and will overwrite its autosave files as well! Use ./scripts/save_settings.sh and ./scripts/load_autosave -m to save and load the correct things. Actually, just don’t use this on a machine!)
    - Uses the apx1 IOC executable
- shadobox
    - Uses a 13SIM1: prefix instead of TELE1:
    - Does not have any autosave files
    - Uses the ADSimDetector IOC executable
- qd
  - Will reuse and overwrite your existing autosave files if there are changes, but usually that's fine.
- xrf1
  - This will overwrite your existing autosave files, so don't run this on a live machine with hardware.