import sys, time
from os import path
from pydm import Display
from PyQt5 import QtGui, QtCore, QtWidgets, uic
from dmc_dict import DMC_PARAMETERS
from dmc_dbase import UTILS, DMCDatabase
from epics import PV
from time import sleep
import configparser
import glob
import pydm

        
class HistoricCfgWidget(QtWidgets.QWidget):
  def __init__(self, parent=None):
    super(HistoricCfgWidget, self).__init__(parent=parent)
    uic.loadUi('historic.ui', self)    


if __name__ == '__main__':
  app = QtWidgets.QApplication(sys.argv)
  c = HistoricCfgWidget()
  c.show()
  sys.exit(app.exec_())
        
        
