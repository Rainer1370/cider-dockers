#!/home/sigray/.conda/envs/pydm/bin/python
import sys, time
from os import path
from pydm import Display
from PyQt5 import QtGui, QtCore, QtWidgets
from dmc_dict import DMC_PARAMETERS
from dmc_dbase import UTILS, DMCDatabase
from epics import PV
from time import sleep
import configparser
import glob

"""
def load_autosave(filename=None):
  pvs = list()
  with open(filename, 'r') as autosavefile:
    lines  = autosavefile.readlines()
    for pvname in lines:
      if pvname.startswith('#') or pvname.startswith('<'):
        continue
      pv = pvname.split()
      pvs.append([pv[0], pv[1]])
  return pvs


  # Build the dmc parameters dictionary
  brd = {}
  brd[f'{DEV}'] = {}
  for board in dmc_boards:
    brd[f'{DEV}'][board] = {}
    for p in dmc_brd_common:
      brd[f'{DEV}'][board][p] = ''
    for ch in dmc_channels:
      brd[f'{DEV}'][board][ch] = {}
      brd[f'{DEV}'][board][ch] = {**chn_dict.copy()}


"""

def pvlist2pvdict(pvlist):
	dmc = {}
	for i,k in enumerate(pvlist):
		if i == 0:
			dmc = {pvlist[i]:{}}
			d=dmc
		else:    
			d[pvlist[i-1]]={pvlist[i]:{}}
			d=d[pvlist[i-1]]
	return dmc
	
  def autosave_extract(self, file_path):
    with open(file_path, 'r') as file:
      lines = file.readlines()
    autosave_data = ''
    for pvdata in lines:
      if pvdata.startswith('#') or pvdata.startswith('<') or pvdata.startswith(' '):
        continue
      pvname = pvdata.split()[0]
      pvval  = ' '.join(pvdata.split()[1:])
      autosave_data += f'{pvname}={pvval}\n'
    return autosave_data

  def load_autosave(self, path=None):
    if path == None:
      print('ERROR: Missing autosave path.')
      return None
    else:
      print(f'Reading autosave files from: {path}')
    file_list = glob.glob(path)
    autosave_data = ''
    for file_path in file_list:
      autosave_data += autosave_extract(file_path)
    return autosave_data

path = "/opt/epics/iocData/ioc-src-motion/autosave/*.sav"
pvs = load_autosave(path)
print(pvs)

