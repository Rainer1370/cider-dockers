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
import pydm

class DMCDisplay(Display):
  def __init__(self, parent=None, args=None, macros=None):
    super(DMCDisplay, self).__init__(parent=parent, args=args, macros=macros)
    self.pB_Load.clicked.connect (lambda: self.load_subset(args, macros))
    self.pv_comp = {} # it stores the object.pv original and db values

  def ui_filename(self):
    return '1.ui'

  def ui_filepath(self):
    return path.join(path.dirname(path.realpath(__file__)), self.ui_filename())

  def get_widget(self, args=None, macros=None, pvname=None):
    ''' Returns the widget associated to channel access pv '''
    import pydm
    widget = self.PyDMEmbeddedDisplay
    print( widget.findChildren(QtCore.QObject))
    print( widget.findChildren(pydm))
    fields = widget.findChildren(pydm.widgets.line_edit.PyDMLineEdit)
    print (fields)


  def load_subset(self, args=None, macros=None):
    '''
    --- Examples ---
    lineEditWidget.set_channel('myChannel')
    current_value = lineEditWidget.value
    lineEditWidget.send_value(42)
    ----------------
    widget = self.PyDMEmbeddedDisplay
    tab_widget = widget.findChild(QtWidgets.QTabWidget, "tabWidget")
    tab_widget.count()
    tab_widget.tabText(tab_widget.currentIndex())
    tab_widget.setCurrentIndex(1)
    w.setEnabled(False)
    for widget in child_widgets:
        print(widget.metaObject().className())
        #print(widget.findChildren(QtWidgets.QWidget))
    '''
    # load subset settings from database:
    '''
    #print(u.load_db_autosave())
    #print(u.load_db_subset("2023-02-22 14:58:57"))
    #print(u.load_db_subset())
    '''
    dbname = "dmc_settings.db"
    macros = {'IOC' : 'ioc-src-motion'}
    u = UTILS(dbname, macros)
    db_values = u.load_db_subset().split('\n')
    #print('db subset')
    #print(db_values)
    subset = self.read_subset(args, macros)
    #print('gui subset')
    #print(subset)    

    self.pv_comp = {} # reset storage

    for i, (k, v) in enumerate(subset.items()):
      val = v.split("=")[1].replace('\n','')
      dbv = db_values[i].split("=")[1]
      #print(f'{i} {k} {val} {dbv}')      
      if (self.pv_diff(k,val,dbv)):
        self.pv_comp[k] = (val,dbv)

    for k, v in self.pv_comp.items():
      print(k,v)

  def save_subset(self, args=None, macros=None):

    subset = self.read_subset(args, macros)
    print('subset')
    print(subset)
    #test load and compare with database
    #modify gui values and load subset
    #compare and put color in differences

  def read_subset(self, args=None, macros=None):
    ''' Reads GUI subset of parameters and returns a dictionary '''    
    subset = {}

    #widget = self.findChild(self.PyDMEmbeddedDisplay, PyDMEmbeddedDisplay)
    #tab_widget = display_widget.findChild(QtWidgets.QTabWidget, "tabWidget")
    #pydm_widget = tab_widget.findChild(PyDMLineEdit, "PyDMLineEdit_HLM")
    widget = self.PyDMEmbeddedDisplay
    tab_widget = widget.findChild(QtWidgets.QTabWidget, "tabWidget")
    tab_widget.setCurrentIndex(1)
    channels = tab_widget.count()
    for ch in range(channels):
      tab_widget.setCurrentIndex(ch)
      #print(tab_widget.tabText(tab_widget.currentIndex()))
      w = tab_widget.currentWidget()      
      child_widgets = w.findChildren(QtWidgets.QWidget)
      for widget in child_widgets:
          if widget.metaObject().className() == 'PyDMLineEdit':
            #print(widget.objectName(), widget.channel.split('ca://')[1], widget.value)            
            pvname = widget.channel.split('ca://')[1]
            value  = widget.value
            if pvname[0] == '\n': continue            
            subset[widget] = f'{pvname}={value}\n'
    return subset

  def pv_diff(self, widget, val, dbv):
    ''' Compares the PV values and returns True if not equal '''
    if val != dbv:
      color = QtGui.QColor(QtCore.Qt.yellow).name()
      widget.setStyleSheet(f'background-color: {color};')      
      return True
    else:
      widget.setStyleSheet(";")
    return False

