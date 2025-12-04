# CIDER GUI
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

The CIDER GUI allows users to interact with CIDER dockers and IOCs through a GUI.

# Requirements
- [pyenv](https://github.com/pyenv/pyenv): For managing multiple versions of python
- [poetry](https://python-poetry.org/docs/#installation): For managing the python packages
- Python 3.11
- [PyCharm Community](https://www.jetbrains.com/edu-products/download/other-PCE.html)

pyenv, poetry, and Pycharm can be installed by running initialize_system.sh. However, the manual instructions are still included below.

## Install pyenv
1. Install pyenv dependencies
2. Install Qt Designer dependencies
```commandline
sudo dnf install install gcc make patch zlib-devel bzip2 bzip2-devel readline-devel sqlite sqlite-devel openssl-devel tk-devel libffi-devel xz-devel
sudo dnf install xcb-util-cursor
```

2. Install pyenv in a terminal
3. Add the printed lines to your ~/.bashrc
4. Restart your shell:
5. Install the required version of Python with pyenv:

```commandline
curl https://pyenv.run | bash
echo """# pyenv 
export PYENV_ROOT="$HOME/.pyenv"
[[ -d $PYENV_ROOT/bin ]] && export PATH="$PYENV_ROOT/bin:$PATH"
eval "$(pyenv init -)""" >> ~/.bashrc
exec "$SHELL"
pyenv install 3.11
```

## Install poetry and set up the environment
1. Install poetry
1. Switch to Python 3.11
2. Make poetry use the correct Python version
3. Enter the poetry environment
4. Install packages

```commandline
curl -sSL https://install.python-poetry.org | python3 -
pyenv local 3.11
# If this doesn't work use: poetry env use $(pyenv which python --path)
poetry env use 3.11
poetry shell
poetry install

```

## Install PyCharm
1. Download PyCharm Community from their website
2. Extract the tar file
3. Go to the extracted folder and run `pycharm.sh`
```bash
cd pycharm-community-2023.3.2/bin
./pycharm.sh
```
4. Create the desktop shortcut by going to Tools > Create Desktop Shortcut in PyCharm
5. Re-log in if you don't see it in your apps
6. Install plugins
   - Open the action bar: **Ctrl + Shift + A**
   - Search for Plugins
   - Install:
      - File Watchers
      - Docker
      - Reloadium
      - Github Copilot

# Setup
## Development
The following must be done in the poetry shell. Make sure the shell has the CIDER environment set up.

### Qt Designer
To open QT Designer, use the desktop shortcut or run: `pyside6-designer`. If it doesn't show up,
you may have to log out and back in.

### Set up the PyCharm environment
This repository includes a few file watchers to automatically do things when files change:

- PyUIC: When QT .ui files change, convert them to a .py file
- black: Format python code
- isort: Sort python imports

To set this up, open PyCharm:
1. In the bottom right of PyCharm, click **No interpreter > Add New interpreter**
2. Add the python path for your existing poetry environment: `$(poetry run which python)`
   - ![pycharm_python_interpreter](docs/images/add_python_interpreter_to_pycharm.png)

### Dependencies
CIDER Requires some dependencies to be installed on the host machine. These dependencies can be installed by doing:

* ```sudo dnf install xcb-util*```


# Running the GUI
To start the machine creator GUI, make sure your environment variables are set up and run the following in your 
poetry shell:

```bash
cd cider
python -m controller.main_window
```

# Distribution
This repository and the CIDER GUI can be distributed as a pyinstaller executable.

To create the executable, run the following in the poetry shell:

```commandline
pyinstaller cider.spec --noconfirm
```

The executable and its dependencies will be in the `dist` folder.