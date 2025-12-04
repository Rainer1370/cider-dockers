from PySide6 import QtWidgets
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QPushButton, QTableWidgetItem, QWidget

from cider.ui.process_management_table import Ui_ProcessManagement
from cider.view.utils import open_widget


class AlignDelegate(QtWidgets.QStyledItemDelegate):
    """
    This delegate is used to center align all cells in a table
    Source: https://stackoverflow.com/questions/52644371/how-to-align-all-items-in-a-column-to-center-in-qtablewidget # noqa
    """

    def initStyleOption(self, option, index):
        super(AlignDelegate, self).initStyleOption(option, index)
        option.displayAlignment = Qt.AlignCenter


class DockerManagementTable(QWidget):
    def __init__(self):
        super().__init__()
        self.ui = Ui_ProcessManagement()
        self.ui.setupUi(self)

        self.ui.label.setText("Docker Management")

        # Center the entire table
        delegate = AlignDelegate(self.ui.tableWidget)
        self.ui.tableWidget.setItemDelegate(delegate)

        self.ui.tableWidget.setColumnWidth(0, 15)

    def add_row(self, name: str, status: str):
        """
        Adds a row for a docker container.

        :param name: Docker container name
        :param status: Docker container status
        """

        checkbox = self.create_centered_checkbox()
        name_label = QTableWidgetItem(name)
        status_label = QTableWidgetItem(status)
        build_button = QPushButton("Build")
        attach_button = QPushButton("Attach")

        row = self.ui.tableWidget.rowCount()
        self.ui.tableWidget.insertRow(row)

        self.ui.tableWidget.setCellWidget(row, 0, checkbox)
        self.ui.tableWidget.setItem(row, 1, name_label)
        self.ui.tableWidget.setItem(row, 2, status_label)
        self.ui.tableWidget.setCellWidget(row, 3, build_button)
        self.ui.tableWidget.setCellWidget(row, 4, attach_button)

    def create_centered_checkbox(self):
        checkbox = QCheckBox()
        checkbox.setStyleSheet("margin-left:5; margin-right:5;")
        return checkbox


def main():
    widget = DockerManagementTable()
    widget.add_row("test", "1")
    widget.add_row("test", "2")
    widget.show()
    return widget


if __name__ == "__main__":
    open_widget(main)
