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
	
def autosave_extract(file_path):
  with open(file_path, 'r') as file:
    lines = file.readlines()
  pvlist  = list()
  keylist = list()
  vallist = list()

  for pvdata in lines:
    if pvdata.startswith('#') or pvdata.startswith('<') or pvdata.startswith(' '):
      continue
    pvname = pvdata.split()[0]
    pvval  = ' '.join(pvdata.split()[1:])
    pvlist.append([pvname, pvval])
    
    # splitted pvname in dict_keys string (names) and (field)
    if '.' in pvname:
      names  = pvname.split('.')[0].split(':')
      field  = pvname.split('.')[1]
      names.append(f'.{field}')
    else:
      names  = pvname.split(':')
    keylist.append(names)
    vallist.append(pvval)
  return pvlist, keylist, vallist


def load_autosave(path=None):
  # Get a list of file paths that match the pattern
  file_list = glob.glob(path)
  dmc = DMC_PARAMETERS
  DEV = dmc.DEV
  brd = {}
  brd[f'{DEV}'] = {}
  



  # Loop through the list of file paths and open each file
  for file_path in file_list:
    pvlist, keylist, vallist = autosave_extract(file_path)
    for keys in keylist:
      print(pvlist2pvdict(keys))
      #print(brd)
    print(80*"=")
    #print(d['SGSRC03R']['DMC01']['A']['.DVAL'])
    break
    '''
      with open(file_path, 'r') as file:
        lines = file.readlines()
      pvs = list()
      for pvdata in lines:
        if pvdata.startswith('#') or pvdata.startswith('<') or pvdata.startswith(' '):
          continue
        pvname = pvdata.split()[0]
        pvval  = ' '.join(pvdata.split()[1:])
        pvs.append([pvname, pvval])
        # splitted pvname in dict_keys string (names) and (field)
        if '.' in pvname:
          names  = pvname.split('.')[0].split(':')
          field  = pvname.split('.')[1]
          n_keys = len(names) + 1
        else:
          names  = pvname.split(':')
          field  = None
          n_keys = len(names)
        # PRoblem: how to convert:
        #['SGSRC03R', 'DMC', 'scanH']  
        #into:
        #['SGSRC03R']['DMC']['scanH']

        if field:
            mystring = f'{names}[\'.{field}\'] = {pvval}'
        else:
   ['SGSRC03R', 'DMC', 'scanH']       mystring = f'{names} = {pvval}'

        print(mystring)
        ##eval(f'{mystring}')
    '''


    """
# Create a formatted string
my_string = "d['key1']['key2']"

# Create an empty dictionary
my_dict = {}

# Use eval() to create the dictionary keys and values
eval(f"{my_string} = 'value'")

# Print the dictionary
print(my_dict)

{'key1': {'key2': 'value'}}


      #for pv in pvs:
      #  print(f'{pv[0]} = {pv[1]}')
      keys = list()
      for p in pvs:
        if '.' in p[0]:
          names  = p[0].split('.')[0].split(':')
          field  = p[0].split('.')[1]
          n_keys = len(names) + 1
        else:
          names  = p[0].split(':')
          field  = None
          n_keys = len(names)
        
        uniques = list()
        #print(names, field)
        keys.append(names[1])
      
      print(list(keys))


        #return False
        #for n in names:
          #print(repr(n))
          #brd[f'{DEV}']={}
          #uniques.append(set(n))

        #print(uniques)

#        names = names[-1]
#        print(names, field)        
        #print(brd[f'{DEV}'])
        #break
        #print(f'{DEV}', names[n-1], p[1])
        #brd[f'{DEV}'][names[n-1]] = p[1]
        #print(f'{DEV}')
        #print(names[n-1])
        #print(p[1])
        #brd[f'{DEV}'][f'{names[n-1]}'] = f'{p[1]}'
        
        if n == 2:
          print(f'{DEV}', names[n-1], p[1])
          brd[f'{DEV}'][names[n-1]] = p[1]

        elif n == 3:
          brd[f'{DEV}'][names[n-1][names[n-2] = p[1]
        elif n == 4:
          brd[f'{DEV}'][names[n-1][names[n-2][names[n-3] = p[1]
        elif n == 5:
          brd[f'{DEV}'][names[n-1][names[n-2][names[n-3][names[n-4] = p[1]
        
        #print(n, names)
#      for k, v in brd.items():
#        print(k, v)

#        for name in names:
#          brd[f'{DEV}'][name] =
    """
          


if __name__ == '__main__':
  path = "/opt/epics/iocData/ioc-src-motion/autosave/*.sav"
  pvs = load_autosave(path)
  #print(pvs)

