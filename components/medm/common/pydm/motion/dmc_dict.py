#!/usr/bin/python

class DMC_PARAMETERS():  
  autosave_path = ''
  DEV = 'SGSRC03R'  
  
  dmc_brd_common = [\
      ':COMMERR_STATUS'       , ':START_STATUS', ':ERROR_MON'             ,\
      ':Galil0Bi0_STATUS.DESC',    ':Galil0Bi0_STATUS.RVAL'               ,\
      ':Galil0Bi1_STATUS.DESC',    ':Galil0Bi1_STATUS.RVAL'               ,\
      ':Galil0Bi2_STATUS.DESC',    ':Galil0Bi2_STATUS.RVAL'               ,\
      ':Galil0Bi3_STATUS.DESC',    ':Galil0Bi3_STATUS.RVAL'               ,\
      ':Galil0Bi4_STATUS.DESC',    ':Galil0Bi4_STATUS.RVAL'               ,\
      ':Galil0Bi5_STATUS.DESC',    ':Galil0Bi5_STATUS.RVAL'               ,\
      ':Galil0Bi6_STATUS.DESC',    ':Galil0Bi6_STATUS.RVAL'               ,\
      ':Galil0Bi7_STATUS.DESC',    ':Galil0Bi7_STATUS.RVAL'               ,\
      ':Galil1Bi0_STATUS.DESC',    ':Galil1Bi0_STATUS.RVAL'               ,\
      ':Galil1Bi1_STATUS.DESC',    ':Galil1Bi1_STATUS.RVAL'               ,\
      ':Galil1Bi2_STATUS.DESC',    ':Galil1Bi2_STATUS.RVAL'               ,\
      ':Galil1Bi3_STATUS.DESC',    ':Galil1Bi3_STATUS.RVAL'               ,\
      ':Galil1Bi4_STATUS.DESC',    ':Galil1Bi4_STATUS.RVAL'               ,\
      ':Galil1Bi5_STATUS.DESC',    ':Galil1Bi5_STATUS.RVAL'               ,\
      ':Galil1Bi6_STATUS.DESC',    ':Galil1Bi6_STATUS.RVAL'               ,\
      ':Galil1Bi7_STATUS.DESC',    ':Galil1Bi7_STATUS.RVAL'               ,\
      ':Galil2Bi0_STATUS.DESC',    ':Galil2Bi1_STATUS.DESC'               ,\
      ':Galil2Bi2_STATUS.DESC',    ':Galil2Bi3_STATUS.DESC'               ,\
      ':Galil2Bi4_STATUS.DESC',    ':Galil2Bi5_STATUS.DESC'               ,\
      ':Galil2Bi6_STATUS.DESC',    ':Galil2Bi7_STATUS.DESC'               ,\
      ':Galil0Bo0_CMD.DESC'   ,':Galil0Bo0_CMD' ,':Galil0Bo0_STATUS.RVAL' ,\
      ':Galil0Bo1_CMD.DESC'   ,':Galil0Bo1_CMD' ,':Galil0Bo1_STATUS.RVAL' ,\
      ':Galil0Bo2_CMD.DESC'   ,':Galil0Bo2_CMD' ,':Galil0Bo2_STATUS.RVAL' ,\
      ':Galil0Bo3_CMD.DESC'   ,':Galil0Bo3_CMD' ,':Galil0Bo3_STATUS.RVAL' ,\
      ':Galil0Bo4_CMD.DESC'   ,':Galil0Bo4_CMD' ,':Galil0Bo4_STATUS.RVAL' ,\
      ':Galil0Bo5_CMD.DESC'   ,':Galil0Bo5_CMD' ,':Galil0Bo5_STATUS.RVAL' ,\
      ':Galil0Bo6_CMD.DESC'   ,':Galil0Bo6_CMD' ,':Galil0Bo6_STATUS.RVAL' ,\
      ':Galil0Bo7_CMD.DESC'   ,':Galil0Bo7_CMD' ,':Galil0Bo7_STATUS.RVAL' ,\
      ':Galil0Bo8_CMD.DESC'   ,':Galil0Bo8_CMD' ,':Galil0Bo8_STATUS.RVAL' ,\
      ':Galil0Bo9_CMD.DESC'   ,':Galil0Bo9_CMD' ,':Galil0Bo9_STATUS.RVAL' ,\
      ':Galil0Bo10_CMD.DESC'  ,':Galil0Bo10_CMD',':Galil0Bo10_STATUS.RVAL',\
      ':Galil0Bo11_CMD.DESC'  ,':Galil0Bo11_CMD',':Galil0Bo11_STATUS.RVAL',\
      ':Galil0Bo12_CMD.DESC'  ,':Galil0Bo12_CMD',':Galil0Bo12_STATUS.RVAL',\
      ':Galil0Bo13_CMD.DESC'  ,':Galil0Bo13_CMD',':Galil0Bo13_STATUS.RVAL',\
      ':Galil0Bo14_CMD.DESC'  ,':Galil0Bo14_CMD',':Galil0Bo14_STATUS.RVAL',\
      ':Galil0Bo15_CMD.DESC'  ,':Galil0Bo15_CMD',':Galil0Bo15_STATUS.RVAL',\
      ]

  dmc_boards    = [':DMC01', ':DMC02', ':DMC03', ':DMC04', ]
  dmc_channels  = [':A',':B',':C',':D',':E',':F',':G',':H', ]
  
  brd_name = 'DMC01' # default board name (changed as needed)

  chn_dict  = {'.DESC': '', '.HLS' : '', '.HOMR': '', '.LLS' : '', '.RBV' : '',
               '.STOP': '', '.TWF' : '', '.TWR' : '', '.TWV' : '', '.VAL' : '', 
               '.ACCL': '', '.BACC': '', '.BDST': '', '.BVEL': '', '.DHLM': '',
               '.DIR' : '', '.DLLM': '', '.DVAL': '', '.EGU' : '', '.ERES': '',
               '.FRAC': '', '.HLM' : '', '.LLM' : '', '.MRES': '', '.OFF' : '',
               '.RDBD': '', '.RTRY': '', '.VBAS': '', '.VELO': '', '.VMAX': '', 
              }

  RD_ONLY = ['.HLS', '.LLS', '.RBV']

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

def test():
  dmc    = DMC_PARAMETERS
  prefix = dmc.DEV
  brd    = ':DMC01'
  '''
  dmc.brd[f'{prefix}'][':DMC01'][':A']['.DESC'] = 'DMC01:A Description'
  dmc.brd[f'{prefix}'][':DMC02'][':Galil0Bo15_CMD.DESC'] = 'Common DMC02 Description'
  
  print(40 * '-')
  print(dmc.brd[f'{prefix}'][':DMC01'][':A']['.DESC'])
  print(40 * '-')
  print(dmc.brd[f'{prefix}'][':DMC01'][':Galil0Bo15_CMD.DESC'])
  print(40 * '-')
  print(40 * '-')
  print(dmc.brd[f'{prefix}'][':DMC02'][':A']['.DESC'])
  print(40 * '-')
  print(dmc.brd[f'{prefix}'][':DMC02'][':Galil0Bo15_CMD.DESC'])
  print(40 * '-')
  '''
  '''
  #Test this above with ioc runing
    
    for key, value in dmc.brd[f'{prefix}'][f'{brd}'].items():
      if type(value) != dict:
        k = f'{prefix}{brd}{key}'
        val = dmc.brd[f'{prefix}'][f'{brd}'][key]
        print(f'{k} = {val}')
      else:
        for kk, vv in value.items():
          k = f'{prefix}{brd}{key}{kk}'
          val = dmc.brd[f'{prefix}'][f'{brd}'][key][kk]
          print(f'{k} = {val}')
  '''

  """
  dmc.brd[f'{prefix}'][':DMC01'][':A']['.DESC'] = 'DMC01:A Description'
  dmc.brd[f'{prefix}'][':DMC02'][':Galil0Bo15_CMD.DESC'] = 'Common DMC02 Description'
  
  print(40 * '-')
  print(dmc.brd[f'{prefix}'][':DMC01'][':A']['.DESC'])
  print(40 * '-')
  print(dmc.brd[f'{prefix}'][':DMC01'][':Galil0Bo15_CMD.DESC'])
  print(40 * '-')
  print(40 * '-')
  print(dmc.brd[f'{prefix}'][':DMC02'][':A']['.DESC'])
  print(40 * '-')
  print(dmc.brd[f'{prefix}'][':DMC02'][':Galil0Bo15_CMD.DESC'])
  print(40 * '-')

  dmc.brd[f'{prefix}'][':DMC04'][':A']['.DESC'] = 'DMC04:A Description'
  dmc.brd[f'{prefix}'][':DMC03'][':Galil0Bo15_CMD.DESC'] = 'Common DMC03 Description'

  print(40 * '-')
  print(dmc.brd[f'{prefix}'][':DMC04'][':A']['.DESC'])
  print(40 * '-')
  print(dmc.brd[f'{prefix}'][':DMC03'][':Galil0Bo15_CMD.DESC'])
  print(40 * '-')
  print(dmc.brd[f'{prefix}'][':DMC01'])
  print(40 * '-')
  print(dmc.brd[f'{prefix}'][':DMC01'][':A'])
  print(40 * '-')
  print(dmc.brd[f'{prefix}'][':DMC01'][':H'])
  """
  '''
  print('Needed:')
  print("from dmc_dict import DMC_PARAMETERS")
  print("")
  print("dmc    = DMC_PARAMETERS")
  print("")
  print("To send all board \'brd\' parameters to the database, use:")
  print("prefix = dmc.DEV")
  print("brd    = 'DMC01'")
  print("dmc.brd[f{prefix}][f{:brd}]")
  print("eg.:")
  print("dmc.brd["f"'{prefix}']["f"':{brd}']")
  '''
if __name__ == '__main__' :
  test()

