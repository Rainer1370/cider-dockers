from PyQt5.QtWidgets import QApplication, QMainWindow, QCalendarWidget, QLabel, QVBoxLayout, QWidget
from PyQt5.QtCore import QDate
import sys

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.initUI()

    def initUI(self):
        # Set the window title
        self.setWindowTitle('Calendar Widget')

        # Create a calendar widget
        self.calendar = QCalendarWidget(self)
        self.calendar.setGridVisible(True)

        # Set the current date as the selected date
        self.calendar.setSelectedDate(QDate.currentDate())

        # Create a label to display the selected date
        self.label = QLabel(self)
        self.label.setText(self.calendar.selectedDate().toString())

        # Create a vertical layout and add the calendar and label to it
        vbox = QVBoxLayout()
        vbox.addWidget(self.calendar)
        vbox.addWidget(self.label)

        # Create a widget and set the layout to the vertical layout
        widget = QWidget(self)
        widget.setLayout(vbox)

        # Set the central widget of the main window to the widget
        self.setCentralWidget(widget)

        # Connect the calendar's selectionChanged signal to the updateLabel slot
        self.calendar.selectionChanged.connect(self.updateLabel)

    def updateLabel(self):
        # Update the label with the selected date
        self.label.setText(self.calendar.selectedDate().toString())



if __name__ == '__main__':
    app = QApplication(sys.argv)
    mainWindow = MainWindow()
    mainWindow.show()
    sys.exit(app.exec_())



from PyQt5.QtWidgets import QInputDialog

class MainWindow1(QMainWindow):
    # ...

    def showYearView(self):
        # Get the selected date
        selectedDate = self.calendar.selectedDate()

        # Show a dialog box with the year view of the selected date
        year = selectedDate.year()
        month = selectedDate.month()
        day = selectedDate.day()
        result, ok = QInputDialog.getInt(self, 'Year View', 'Enter the year:', year)
        if ok:
            selectedYear = QDate(result, month, day)
            self.calendar.setSelectedDate(selectedYear)


from PyQt5.QtWidgets import QPushButton

class MainWindow2(QMainWindow):
    # ...

    def initUI(self):
        # ...

        # Create a button to show the year view
        self.button = QPushButton('Year View', self)
        vbox.addWidget(self.button)

        # Connect the button's clicked signal to the showYearView slot
        self.button.clicked.connect(self.showYearView)

        # ...

    # ...

