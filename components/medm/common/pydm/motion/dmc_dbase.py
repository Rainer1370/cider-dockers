import sqlite3
import time
import sys
from dmc_dict import DMC_PARAMETERS
import glob


class DMCDatabase:
  def __init__(self, db_file):
    self.conn = sqlite3.connect(db_file)
    self.cursor = self.conn.cursor()

  def create_table(self, table_name, columns, overwrite=False):
    columns_str = ", ".join([f"{column[0]} {column[1]}" for column in columns])
    if overwrite:
      self.cursor.execute(f"DROP TABLE IF EXISTS {table_name}")
      self.cursor.execute(f"CREATE TABLE {table_name} ({columns_str})")
    else:
      self.cursor.execute(f"CREATE TABLE IF NOT EXISTS {table_name} ({columns_str})")
    self.conn.commit()

  # def insert_data(self, table_name, data):
  #   columns = ", ".join(data.keys())
  #   placeholders = ", ".join(["?" for _ in data.keys()])        
  #   self.cursor.execute(f"INSERT INTO {table_name} ({columns}) VALUES ({placeholders})", tuple(data.values()))
  #   self.conn.commit()

  def insert_data(self, table_name, data):
    ''' Inserts into database data into given table.'''
    ''' Argument data must be a dictionary'''
    columns = ", ".join(data.keys())
    placeholders = ", ".join(["?" for _ in data.keys()])     
    set_values_str = "DATETIME('now','localtime')"    
    self.cursor.execute(f"INSERT INTO {table_name} ({columns},'date') VALUES ({placeholders},{set_values_str})", tuple(data.values()))
    self.conn.commit()
    return True

  def select(self, table_name, column = '*', where=None):
    query = f"SELECT {column} FROM {table_name}"
    if where:
        query += f" WHERE {where}"
    print(query)
    self.cursor.execute(query)
    return self.cursor.fetchall()

  def select_last(self, table_name, column = '*'):    
    query = f"SELECT {column} FROM {table_name} WHERE {column} IS NOT NULL ORDER BY id DESC LIMIT 1"
    self.cursor.execute(query)
    return self.cursor.fetchall()

  def update(self, table_name, set_values, where):
    ''' TOFIX: add date'''
    print('set_values')
    print(set_values)
    set_values_str = tuple(set_values)
    #set_values_str = ", ".join(f"{key} = ?" for key in set_values)
    print(set_values_str)

    query = f"UPDATE {table_name} SET {set_values_str} WHERE {where}"
    print (query)

    #self.cursor.execute(query, tuple(set_values.values()))
    #self.conn.commit()

  def delete(self, table_name, where):
    query = f"DELETE FROM {table_name} WHERE {where}"
    self.cursor.execute(query)
    self.conn.commit()

  def close_connection(self):
    self.conn.close()

class UTILS:
  '''Utilities class - No GUIs'''
  def __init__(self, dbfile=None, macros = None):
    if dbfile:
      self.db = DMCDatabase(dbfile)
    self.macros     = macros
    self.dmc        = DMC_PARAMETERS
    self.prefix     = self.dmc.DEV
    self.brd_name   = self.dmc.brd_name

  def scr(self, brd_name, brd_data1, column_name = 'autosave'):
    ''' Search Compare Replace items from autosave into database'''
    dmc    = DMC_PARAMETERS
    prefix = dmc.DEV

    brd_data0 = self.db.select_last(f'"{prefix}:{brd_name}"', column_name)[0][0]
    aa = brd_data0.split('\n')    
    bb = brd_data1.split('\n')
    #bb = set(brd_data1.split('\n'))
    brd_diffs = list(set(aa)-set(bb))
    #print(brd_diffs)

    return brd_diffs
    #import numpy as np
    #dif1 = np.setdiff1d(brd_data0.split('\n'),brd_data1.split('\n')) 
    #print(80*'-', 'dif1') 
    #print(dif1)
    #print(80*'-')  
    #dif2 = np.setdiff1d(brd_data1.split('\n'),brd_data0.split('\n'))  
    #print(80*'-', 'dif2') 
    #print(dif2)
    #print(80*'-')  
    #cc   = np.concatenate((dif1, dif2))
    #print(list(cc))

  def update(self, brd_name, brd_diffs, column_name = 'autosave'):
    ''' Updates changes into database'''
    print('KKKKKK')
    dmc    = DMC_PARAMETERS
    prefix = dmc.DEV

    # NEED:
    # Process brd_diffs as "\'autosave\' = \'updated_string\' 
    # or using {} = {} ... 

    self.db.update(f'"{prefix}:{brd_name[1:]}"', brd_diffs, 'id = 1')
    #query = f"UPDATE {column_name} SET {set_values_str} WHERE {where}"

  def save_board(self, brd_name, brd_data, column='parameters'):
    ''' Extracts and reformats dmc_board parameters to enter into dabase'''
    table_name = f'"{self.prefix}:{self.brd_name}"'   
    dmc_data = ''     
    if isinstance(brd_data, dict):
      for p,v in brd_data.items():
        if type(v) != dict:
          dmc_data += f"{p} = {v}\n"
        else:
          for c,vv in v.items():
            dmc_data += f"{p}{c} = {vv}\n"
    else:
      dmc_data = brd_data    
    self.db.insert_data(table_name, {f'{column}' : f"{dmc_data}"})

  def load_db_autosave(self, where = None):
    ''' Reads the complete set of parameters at given date if specified or
        the last entered in the database '''
    return(self.load_db('autosave', where))

  def load_db_subset(self, where = None):
    ''' Reads subset of parameters at given date if specified or
        the last entered in the database '''
    return(self.load_db('parameters', where))

  def load_db(self, column, where = None):
    ''' Reads column FROM dabase'''
    ''' If where is None, then gets the last saved value'''
    ''' Otherwise gets the valuesfor specific date'''
    ''' Examples:'''
    ''' load_db('autosave') '''
    ''' load_db('parameters', "2023-02-22 14:58:57") '''
    ''' Returns a string of PVs with the values separated by \n'''
    table_name = f'"{self.prefix}:{self.brd_name}"'        
    if not where:
      dmc_subset = self.db.select_last(table_name, column)[0][0]
    else:
      where = f'date = "{where}"'
      dmc_subset = self.db.select(table_name, column, where)[0][0]
    return dmc_subset

  def read_autosave_all(self):
    '''Reads all atutosave files in autosave directory and return pvs and values'''
    if not macros:    
      print('Error: missing macros macros[\'IOC\'] in argument.')
      return False
    ioc_name = self.macros['IOC']
    autosave_data = ''
    autosave_path = f'/opt/epics/iocData/{ioc_name}/autosave/*.sav'
    print(f'Reading autosave files from: {autosave_path}')
    file_list = glob.glob(autosave_path)
    for file_path in file_list:
      autosave_data += self._read_autosave_file(file_path)
    return autosave_data 

  def _read_autosave_file(self, file_path):
    '''Reads an autosave file and extract pvnames and values in text format'''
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

  def save_db_autosave(self, column = 'autosave'):
    '''Saves the contents of autosave directory to dbase autosave column'''
    table_name = f'"{self.prefix}:{self.brd_name}"'
    dmc_data = self.read_autosave_all()     
    res = self.db.insert_data(table_name, {f'{column}' : f'{dmc_data}'})
    if res:
      print('Snapshoot done successfully.')
    return dmc_data

  def load_current(self, current=None):
    '''Gets the values in the GUI widgets'''
    '''This should be called by the GUI'''
    self.current = current

  def autosave_compare(self):
    '''Compare current subset values and from loaded dated given autosave columns'''
    '''For example: User load values from selected date.'''
    '''This method returns the differences from loaded and saved in autosave'''
    current   = self.load_current()
    if not current:
      print('ERROR: Current values not loaded.')
      return False
    
    autosaved = self.read_autosave_all()


    # # Search, Compare and Replace changed items:
    # brd_diffs = self.scr(brdname, autosave, 'autosave')
    # # Replace/Update changed items:
    
    # print ("llllll")
    # self.update(brd, brd_diffs, 'autosave')
    

    # brdname  = self.devname.split(":")[1]
    # brd    = f':{brdname}'    
    # print(f'Save {brdname} autosave settings into database')

    # # Save changed items only:
    # #util.save_board(brd, autosave, 'autosave')

def create_database(dbname, overwrite=False):
  # Create a database object  
  db       = DMCDatabase(dbname)
  dmc      = DMC_PARAMETERS  
  prefix   = dmc.DEV

  # Create a table
  boards   = ['DMC01','DMC02','DMC03','DMC04',]

  for b in boards:
    db.create_table(f'"{prefix}:{b}"', [("id", "INTEGER PRIMARY KEY AUTOINCREMENT"), 
                                        ("date", "DATE"), 
                                        ("parameters", "TEXT"),
                                        ("autosave", "TEXT")],
                   overwrite)   
  print(f'\n   Database {dbname} created successfully.')
  #util     = UTILS(db)
  #brd_name = ':DMC01'
  #brd_data = dmc.brd[prefix][brd_name]
  #util.save_board(brd_name, brd_data)

def test_load(dbname):
  db       = DMCDatabase(dbname)
  dmc      = DMC_PARAMETERS
  util     = UTILS(db)
  prefix   = dmc.DEV

  brd_name = 'DMC01'
  brd_data = util.load_board(f'{brd_name}')
  dmc_data = brd_data[0][2:][0].split("\n")[:-1]


  for d in dmc_data:    
    dmc_pv  = d.split('=')[0][:-1]
    dmc_val = d.split('=')[1]
    dmc.brd[prefix][f':{brd_name}'][dmc_pv] = dmc_val

  for k, v in dmc.brd[prefix][f':{brd_name}'].items():
    if type(v) != dict:
      print(f'{prefix}:{brd_name}{k}', v)
  return False


def test_autosave(dbname, macros):
  u = UTILS(dbname, macros)
  print(u.load_db_autosave())
  print(u.load_db_subset("2023-02-22 14:58:57"))
  print(u.load_db_subset())
  print(u.save_db_autosave())
  

if __name__ == '__main__':
  dbname = "dmc_settings.db"
  macros = {'IOC' : 'ioc-src-motion'}
  #create_database(dbname, overwrite=True)
  test_autosave(dbname, macros)
  #test_load(dbname)

