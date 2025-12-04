from PyQt5 import QtCore, QtGui, QtWidgets, Qt, uic
from ui_historiccfgwidget import Ui_HistoricCfgWidget
from messagedialogs import MessageDialogs
import datetime, time
import os
import sys
#from qrc_icepapcms import *

class HistoricCfgWidget(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super(HistoricCfgWidget, self).__init__(parent=parent)
        ##QtWidgets.QWidget.__init__(self, parent)
        ##self = Ui_HistoricCfgWidget()
        #uic.loadUi('historic.ui', self)  
        uic.loadUi('historiccfgwidget.ui', self)  
        #self.show()
        ##self.setupUi(self)
        self.icepap_driver = None
        self.selectedCfg = None
        self.selectedDays = {}
        #print(self.findChildren(QtWidgets.QWidget))
        #for widget in self.findChildren(QtWidgets.QWidget):
        #   print(widget, widget.objectName())
        #return None
        ##QtCore.QObject.connect(self.calendarWidget, QtCore.SIGNAL("clicked(const QDate&)"),self.daySelected)
        self.calendarWidget.clicked.connect        (lambda: self.daySelected(self.calendarWidget.selectedDate()))
        self.btnBack.clicked.connect               (lambda: self.btnBackClicked())
        self.saveButton.clicked.connect            (lambda: self.saveButton_on_click())
        self.deleteButton.clicked.connect          (lambda: self.deleteButton_on_click())
        self.listWidget.currentTextChanged.connect (lambda: self.listWidgetChanged(self.listWidgetChanged.currentItem()))
        ##QtCore.QObject.connect(self.btnBack, QtCore.SIGNAL("clicked()"),self.btnBackClicked)
        ##QtCore.QObject.connect(self.listWidget, QtCore.SIGNAL("currentTextChanged (const QString&)"),self.listWidgetChanged)
        ##QtCore.QObject.connect(self.saveButton, QtCore.SIGNAL("clicked()"),self.saveButton_on_click)
        ##QtCore.QObject.connect(self.deleteButton, QtCore.SIGNAL("clicked()"),self.deleteButton_on_click)
        self.stackedWidget.setCurrentIndex(1)
    def setCfgPage(self, pagedriver):
        self.pagedriver = pagedriver
        
    def fillData(self, driver):
        """ TO-DO STORM review"""
        self.stackedWidget.setCurrentIndex(0)
        self.saveButton.setEnabled(False)
        self.deleteButton.setEnabled(False)
        
        for date in self.calendarWidget.dateTextFormat():
            self.calendarWidget.setDateTextFormat(date, QtGui.QTextCharFormat())
        self.selectedDays = {}
        self.icepap_driver = driver
        self.txtName.setText("")
        self.txtDescription.setText("")
        for cfg in self.icepap_driver.historic_cfgs:
            datetime = cfg.date            
            
            #datetime = time.localtime(date)
            #qdate = QtCore.QDate(datetime.tm_year,datetime.tm_mon,datetime.tm_mday)
            qdate = QtCore.QDate(datetime.year,datetime.month,datetime.day)
            cfgdate = qdate.toPyDate().ctime()
            if self.selectedDays.has_key(cfgdate):
                self.selectedDays[cfgdate].append([cfg.date, cfg])
            else:
                format=QtGui.QTextCharFormat()
                format.setBackground(QtGui.QColor(255,255,0))
                self.calendarWidget.setDateTextFormat(qdate, format)
                self.selectedDays[cfgdate] = [[cfg.date, cfg]]
        self.daySelected(self.calendarWidget.selectedDate())
    
    def daySelected(self, qdate):
        print(str(qdate))
        date = qdate.toPyDate().ctime()
        print(date)
        return False
        if self.selectedDays.has_key(date):
            daylist = self.selectedDays[date]
            if len(daylist) == 1:
                self.fillCfgData(daylist[0])
            else:
                self.stackedWidget.setCurrentIndex(1)
                self.fillDayCfgs(daylist)
                
    def fillDayCfgs(self,cfgs):
        self.listWidget.clear()
        self.listDict = {}
        for date, cfg in cfgs:
            key = date.ctime()
            self.listDict[key] = [date, cfg]
            self.listWidget.addItem(key)
            
    def listWidgetChanged(self, name):
        name = str(name)
        print(name)
        return False
        if self.listDict.has_key(name): 
            self.fillCfgData(self.listDict[name])
    
    def fillCfgData(self, cfg):
        self.saveButton.setEnabled(True)
        if self.icepap_driver.current_cfg.name == cfg[1].name:
            self.deleteButton.setEnabled(False)
        else:
            self.deleteButton.setEnabled(True)
        self.selectedCfg = cfg
        self.txtName.setText(cfg[1].name)
        self.txtDescription.setText(str(cfg[1].description))
        self.pagedriver.addNewCfg(self.selectedCfg[1])
    
    def btnBackClicked(self):
        self.stackedWidget.setCurrentIndex(0)
    
    
    def deleteButton_on_click(self):
        print("deleteButton_on_click")

        self.stackedWidget.setCurrentIndex(0)
        if MessageDialogs.showYesNoMessage(self, "Historic configuration", "Delete selected configuration ?"):
          print('self.icepap_driver.deleteHistoricCfg(self.selectedCfg[1])')
          print('self.fillData(self.icepap_driver)')
        self.txtName.setText("")
        self.txtDescription.clear()
        self.deleteButton.setEnabled(False)
        
    def saveButton_on_click(self):
        print("saveButton_on_click")

        self.stackedWidget.setCurrentIndex(1)
        name = self.txtName.text()
        desc = self.txtDescription.toPlainText()
        print (name, desc, self.selectedCfg)

        if name == "" or not self.selectedCfg:
            MessageDialogs.showWarningMessage(self, "Store historic configuration", "Fill all required data.")
            return
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print (now)
        return False
        if MessageDialogs.showYesNoMessage(self, "Store historic configuration", "Save configuration information?"):
            self.selectedCfg[1].name = name
            self.selectedCfg[1].description = desc
            #self.icepap_driver.saveHistoricCfg(time.time(), name, desc)
            self.fillData(self.icepap_driver)
        
        


if __name__ == '__main__':
    app = QtWidgets.QApplication(sys.argv)
    c = HistoricCfgWidget()
    c.show()
    sys.exit(app.exec_())
        
        
    
            
