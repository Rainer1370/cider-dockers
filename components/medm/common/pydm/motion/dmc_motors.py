import configparser
from os import path
from pathlib import Path

from dmc_dbase import UTILS, DMCDatabase
from dmc_dict import DMC_PARAMETERS
from epics import PV
from pydm import Display
from PySide6 import QtCore, QtGui, QtWidgets


class DMCDisplay(Display):
    def __init__(self, parent=None, args=None, macros=None):
        super(DMCDisplay, self).__init__(parent=parent, args=args, macros=macros)

        # print(self.get_widget())
        # sys.exit()
        # for i in range(self.layout().count()):
        # widget = self.layout().itemAt(i).widget()
        # if isinstance(widget, QPushButton):
        #    widget.setCheckable(True)

        self.pv_comp = {}  # it stores the object.pv original and db values
        self.ios = None
        # self.msg = None
        self.devname = macros["DEV"]

        self.chvalues = {
            "A": self.PyDMLineEdit_A,
            "B": self.PyDMLineEdit_B,
            "C": self.PyDMLineEdit_C,
            "D": self.PyDMLineEdit_D,
            "E": self.PyDMLineEdit_E,
            "F": self.PyDMLineEdit_F,
            "G": self.PyDMLineEdit_G,
            "H": self.PyDMLineEdit_H,
        }
        self.chnames = {
            "A": self.PyDMLineEdit_A_Name,
            "B": self.PyDMLineEdit_B_Name,
            "C": self.PyDMLineEdit_C_Name,
            "D": self.PyDMLineEdit_D_Name,
            "E": self.PyDMLineEdit_E_Name,
            "F": self.PyDMLineEdit_F_Name,
            "G": self.PyDMLineEdit_G_Name,
            "H": self.PyDMLineEdit_H_Name,
        }
        # self.parse_args(args)
        self.twbuttons = {
            self.PyDMpB_twfA: "A",
            self.PyDMpB_twrA: "A",
            self.PyDMpB_twfB: "B",
            self.PyDMpB_twrB: "B",
            self.PyDMpB_twfC: "C",
            self.PyDMpB_twrC: "C",
            self.PyDMpB_twfD: "D",
            self.PyDMpB_twrD: "D",
            self.PyDMpB_twfE: "E",
            self.PyDMpB_twrE: "E",
            self.PyDMpB_twfF: "F",
            self.PyDMpB_twrF: "F",
            self.PyDMpB_twfG: "G",
            self.PyDMpB_twrG: "G",
            self.PyDMpB_twfH: "H",
            self.PyDMpB_twrH: "H",
        }
        self.PyDMcBox_nc.clicked.connect(lambda: self.lmpolarity(macros))
        self.toolButton.clicked.connect(lambda: self.ShowMore(args, macros))
        self.rb_abs.clicked.connect(lambda: self.absolute(macros))
        self.rb_twk.clicked.connect(lambda: self.tweak(macros))
        self.pB_chA.clicked.connect(
            lambda: self.toggleLineEditWidget(self.PyDMLineEdit_A_Name)
        )
        self.pB_chB.clicked.connect(
            lambda: self.toggleLineEditWidget(self.PyDMLineEdit_B_Name)
        )
        self.pB_chC.clicked.connect(
            lambda: self.toggleLineEditWidget(self.PyDMLineEdit_C_Name)
        )
        self.pB_chD.clicked.connect(
            lambda: self.toggleLineEditWidget(self.PyDMLineEdit_D_Name)
        )
        self.pB_chE.clicked.connect(
            lambda: self.toggleLineEditWidget(self.PyDMLineEdit_E_Name)
        )
        self.pB_chF.clicked.connect(
            lambda: self.toggleLineEditWidget(self.PyDMLineEdit_F_Name)
        )
        self.pB_chG.clicked.connect(
            lambda: self.toggleLineEditWidget(self.PyDMLineEdit_G_Name)
        )
        self.pB_chH.clicked.connect(
            lambda: self.toggleLineEditWidget(self.PyDMLineEdit_H_Name)
        )
        self.pB_io.clicked.connect(lambda: self.shio(args, macros))
        self.pB_Save.clicked.connect(lambda: self.save_settings(args, macros))
        self.pB_Save_All.clicked.connect(lambda: self.save_settings_all(args, macros))
        self.pB_Load.clicked.connect(lambda: self.load_subset(args, macros))
        # self.pB_Load_all.clicked.connect (lambda: self.load_autosave(args, macros))
        self.pB_Apply.clicked.connect(lambda: self.apply_changes(args, macros))

        self.setlmpolarity(self, self.devname)

        pydm_folder = Path(__file__).parent
        medm_script = pydm_folder / "medm_screens"
        self.PyDMSh_MEDM.commands = [f"{medm_script} {self.devname}"]

        # self.pB_info.clicked.connect(self.toggleInfoWidget)
        self.setWindowTitle("MC Board: %s " % self.devname)

        ##self.load_names(macros)
        for btn in self.twbuttons.keys():
            btn.installEventFilter(self)

        # Input and Output window:
        self.ios = GalilIOs(args, macros)

        # Message window:
        # self.msg = GalilMSG(args, macros)

        self.ios.setHidden(True)
        # self.msg.setHidden(True)
        self.toolButton.setArrowType(QtCore.Qt.UpArrow)

    def ui_filename(self):
        return "dmc_motors_home.ui"

    def ui_filepath(self):
        return path.join(path.dirname(path.realpath(__file__)), self.ui_filename())

    def absolute(self, macros):
        for ch in self.chvalues.keys():
            # redirect input channel on PyDMLineEdit_x to ca://${DEV}:x.VAL
            self.chvalues[ch].channel = "ca://%s:%s.VAL" % (self.devname, ch)

    def tweak(self, macros):
        for ch in self.chvalues.keys():
            # redirect input channel on PyDMLineEdit_x to ca://${DEV}:x.TWV
            self.chvalues[ch].channel = "ca://%s:%s.TWV" % (self.devname, ch)

    def ShowMore(self, args, macros):
        checked = self.toolButton.isChecked()
        if not checked:
            self.frame.show()
            self.PyDMEmbeddedDisplay.show()
            self.window().setFixedHeight(788)
            self.toolButton.setArrowType(QtCore.Qt.UpArrow)
        else:
            self.PyDMEmbeddedDisplay.hide()
            self.frame.hide()
            self.window().setFixedHeight(324)
            self.toolButton.setArrowType(QtCore.Qt.DownArrow)

        # QtCore.QTimer.singleShot(0, self.resizeMe)
        return False
        self.frame.setHidden(not self.frame.isHidden())

        w = self.frameGeometry().width()
        #    h  = self.frameGeometry().height()

        if self.frame.isHidden():
            self.setFixedHeight(324)
            # self.resize(w,737)
            self.resize(w, 324)
        else:
            self.setFixedHeight(727)
            # self.resize(w,324)
            self.resize(w, 737)

    def lmpolarity(self, macros):
        if self.PyDMcBox_nc.isChecked():
            self.setlmpolarity(macros["DEV"], "NC")
        else:
            self.setlmpolarity(macros["DEV"], "NO")

    def setlmpolarity(self, device, polarity=None):
        lmpol = PV("%s:LIMITTYPE_CMD" % device)
        if polarity is None:
            lmpol.put("%s" % "NO")
            return True
        lmpol.put("%s" % polarity)

    def eventFilter(self, obj, event):
        if obj in self.twbuttons.keys() and event.type() == QtCore.QEvent.HoverEnter:
            ch = self.twbuttons[obj]
            self.showtwkval(ch)
        return super(DMCDisplay, self).eventFilter(obj, event)

    def showtwkval(self, ch):
        self.PyDMLE_twVal.channel = "ca://%s:%s.TWV" % (self.devname, ch)

    def toggleLineEditWidget(self, widget):
        # widget.setReadOnly(not widget.isReadOnly())
        if widget.isReadOnly():
            widget.setStyleSheet("* { background-color: rgb(255, 255, 255); }")
            widget.setReadOnly(False)
        else:
            widget.setStyleSheet("* { background-color: rgba(0, 0, 0, 0); }")
            widget.setReadOnly(True)

    def load_names(self, macros):
        fname = macros["MNAMES"]
        config = configparser.ConfigParser()
        config.read(fname)
        for ch, le in self.chnames.items():
            m = PV("%s:%s.DESC" % (macros["DEV"], ch))
            m.put("%s" % config["NAMES"][ch])
            le.setReadOnly(True)

        # print(config['NAMES']['A'])     # -> "Channel A motor name"
        # config['CONTROLLERS']['MC01'] = 'MC01'   # update
        # config['CONTROLLERS']['MC02'] = 'MC02'   # create

        # with open('FILE.INI', 'w') as configfile:    # save
        #  config.write(fname)
        # [NAMES]
        # A = Motor 1
        # B = Motor 2
        # C = Motor 3
        # D = Motor 4
        # E = Motor 5
        # F = Motor 6
        # G = Motor 7
        # H = Motor 8

        """
    fname = macros['MNAMES']
    with open(fname,'r') as f:
         lines = f.readlines()
         for motor in lines:
           if motor:
               if motor.startswith('#') or motor.startswith('\n'):
                  continue
               ch   = motor.split('=')[0]
               name = motor.split('=')[1]
               m = PV('%s:%s.DESC' % (macros['DEV'], ch))
               m.put('%s' % name)
               #print ('%s:%s.DESC' % (macros['DEV'], ch))
    for le in self.chnames.values():
      le.setReadOnly(True)
    """

    @QtCore.Slot()
    def shio(self, args, macros):
        if not self.ios:
            pass
            # Input and Output window:
            # self.ios = GalilIOs(args, macros)

        self.ios.setHidden(not self.ios.isHidden())
        return True

    # @QtCore.Slot()
    # def shmsg(self, args, macros):
    #  print('Starting Galil MEDM screens')
    #  #return True
    #
    #  if not self.msg:
    #     pass
    #  #   # Message window:
    #  #   #self.msg = GalilMSG(args, macros)
    #
    #  self.msg.setHidden(not self.msg.isHidden())

    def load_autosave(self, args, macros):
        """Load all values from last autosaved from the database
        autosave column to the board"""
        u = UTILS(dbname, macros)
        u.load_db_autosave()

    def save_settings_all(self, args, macros):
        """Read current autosave settings and store in autosave column
        into the database"""
        u = UTILS(dbname, macros)
        u.save_db_autosave()

    def save_settings(self, args, macros):
        TOCHECK
        """ Read subset of parameters (shown in the GUI) and save
        in parameters column into the database """
        # Two possibilities:
        # 1. Read and process autosave settings.
        # 2. Use pvget and save current settings using dict.
        db = DMCDatabase("dmc_settings.db")
        dmc = DMC_PARAMETERS
        util = UTILS(db)
        prefix = dmc.DEV
        brdname = self.devname.split(":")[1]
        brd = f":{brdname}"
        print(f"Save {brd[1:]} settings into database")

        # Read current values and store them into the dictionary
        for key, value in dmc.brd[f"{prefix}"][f"{brd}"].items():
            if type(value) != dict:
                s = PV(f"{prefix}{brd}{key}")
                value = s.get()
                dmc.brd[f"{prefix}"][f"{brd}"][key] = value
            else:
                for kk, vv in value.items():
                    s = PV(f"{prefix}{brd}{key}{kk}")
                    value = s.get()
                    dmc.brd[f"{prefix}"][f"{brd}"][key][kk] = value

        # Read from dictionary and insert into database
        # now only DMC01
        brd_data = dmc.brd[prefix][brd]
        util.save_board(brd, brd_data)

    def get_widget(self, args=None, macros=None, pvname=None):
        """Returns the widget associated to channel access pv"""
        import pydm

        widget = self.PyDMEmbeddedDisplay
        print(widget.findChildren(QtCore.QObject))
        print(widget.findChildren(pydm))
        fields = widget.findChildren(pydm.widgets.line_edit.PyDMLineEdit)
        print(fields)

    def load_subset(self, args=None, macros=None):
        """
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
        """
        # load subset settings from database:
        dbname = "dmc_settings.db"
        macros = {"IOC": "ioc-src-motion"}
        u = UTILS(dbname, macros)
        db_values = u.load_db_subset().split("\n")
        subset = self.read_subset(args, macros)

        self.pv_comp = {}  # reset storage

        for i, (k, v) in enumerate(subset.items()):
            val = v.split("=")[1].replace("\n", "")
            dbv = db_values[i].split("=")[1]
            # print(f'{i} {k} {val} {dbv}')
            if self.pv_diff(k, val, dbv):
                self.pv_comp[k] = (val, dbv)

        for k, v in self.pv_comp.items():
            print(k, v)

    def read_subset(self, args=None, macros=None):
        """Reads GUI subset of parameters and returns a dictionary"""
        subset = {}

        # widget = self.findChild(self.PyDMEmbeddedDisplay, PyDMEmbeddedDisplay)
        # tab_widget = display_widget.findChild(QtWidgets.QTabWidget, "tabWidget")
        # pydm_widget = tab_widget.findChild(PyDMLineEdit, "PyDMLineEdit_HLM")
        widget = self.PyDMEmbeddedDisplay
        tab_widget = widget.findChild(QtWidgets.QTabWidget, "tabWidget")
        tab_widget.setCurrentIndex(1)
        channels = tab_widget.count()
        for ch in range(channels):
            tab_widget.setCurrentIndex(ch)
            # print(tab_widget.tabText(tab_widget.currentIndex()))
            w = tab_widget.currentWidget()
            child_widgets = w.findChildren(QtWidgets.QWidget)
            for widget in child_widgets:
                if widget.metaObject().className() == "PyDMLineEdit":
                    # print(widget.objectName(), widget.channel.split('ca://')[1], widget.value)
                    pvname = widget.channel.split("ca://")[1]
                    value = widget.value
                    if pvname[0] == "\n":
                        continue
                    subset[widget] = f"{pvname}={value}\n"
        return subset

    def pv_diff(self, widget, val, dbv):
        """Compares the PV values and returns True if not equal"""
        if val != dbv:
            color = QtGui.QColor(QtCore.Qt.yellow).name()
            widget.setStyleSheet(f"background-color: {color};")
            return True
        else:
            widget.setStyleSheet(";")
        return False

    def apply_changes(self, args=None, macros=None):
        print(f"Apply current setings to {brd[1:]} running system")
        # Are you sure(N/y)?

        for k, v in self.pv_comp.items():
            # print(k,v)
            v[0]
            database_value = v[1]
            k.send_value(database_value)

    def calendar(self, args=None, macros=None):
        print("Shows calendar with stored values.TBD")


#  def toggleInfoWidget(self):
#        self.InfoWidget.setHidden(not self.InfoWidget.isHidden())


class GalilIOs(Display):
    def __init__(self, args=None, macros=None):
        super(GalilIOs, self).__init__(args=args, macros=macros)

        # self.cB_shinp.stateChanged.connect(self.galilInput)
        self.cB_shout.stateChanged.connect(self.galilOutput)
        # self.PyDMPB_0.stateChanged.connect(self.setOutput)

        self.show()
        # self.galilInput()
        self.galilOutput()
        self.hide()
        self.show()
        # print(dir(self.PyDMEbb_out))

    def ui_filename(self):
        return "dmc_io.ui"

    def ui_filepath(self):
        return path.join(path.dirname(path.realpath(__file__)), self.ui_filename())

    def setOutput(self):
        pass
        # print(dir(self.PyDMPB_0))
        # return False
        # if self.PyDMPB_0.isPressed():
        #  print("ON ")
        # else:
        #  print("OFF")

    # def galilInput(self):
    #  #self.setFixedSize(self.gridLayout.sizeHint())
    #  if self.cB_shinp.isChecked():
    #    self.PyDMEbb_inp.setHidden(False)
    #    self.PyDMEbb_inp_2.setHidden(False)
    #  else:
    #    self.PyDMEbb_inp.setHidden(True)
    #    self.PyDMEbb_inp_2.setHidden(True)
    #  self.setFixedSize(self.gridLayout.sizeHint())

    def galilOutput(self):
        # self.setFixedSize(self.gridLayout.sizeHint())
        if self.cB_shout.isChecked():
            self.PyDMEbb_out.setHidden(False)
            self.PyDMEbb_out_2.setHidden(False)
        else:
            self.PyDMEbb_out.setHidden(True)
            self.PyDMEbb_out_2.setHidden(True)
        self.setFixedSize(self.gridLayout.sizeHint())


"""
class GalilMSG(Display):
  def __init__(self, args=None, macros=None):
    super(GalilMSG, self).__init__(args=args, macros=macros)
    #print(dir(self.PyDMShcmd))
    
    self.PyDMShcmd.pressed.connect(self.galilScreens)
    self.show()

  def ui_filename(self):
    #return 'dmc_msg.ui'
    return 'pydm_shellcmd.ui'

  def ui_filepath(self):
    return path.join(path.dirname(path.realpath(__file__)), self.ui_filename())

  def galilScreens(self):
    print('Starting Galil MEDM screens')
"""

"""

"""
