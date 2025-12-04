from PyQt5 import QtCore, QtGui, QtWidgets, Qt

class MessageDialogs:

    def showYesNoMessage(self, parent, caption, question):
        return not QtWidgets.QMessageBox.question(parent,caption, question, "Yes", "No")
    showYesNoMessage = classmethod(showYesNoMessage)
    
    def showWarningMessage(self, parent, caption, warning):
        QtWidgets.QMessageBox.warning(parent,caption, warning)
    showWarningMessage = classmethod(showWarningMessage)
    
    def showInformationMessage(self, parent, caption, info):
        QtWidgets.QMessageBox.information(parent,caption, info)
    showInformationMessage = classmethod(showInformationMessage)
    
    def showErrorMessage(self, parent, caption, error):
        QtWidgets.QMessageBox.critical(parent,caption, error)
    showErrorMessage = classmethod(showErrorMessage)
