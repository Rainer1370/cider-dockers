from PySide6.QtWidgets import QWidget

from cider.ui.save_manager import Ui_SaveManager
from cider.view.utils import open_widget


class SaveManagerView(QWidget):
    """
    Container View class of the SaveManagerView widget stores the ui for the
    different Save Load Managers.
    """

    def __init__(self):
        super().__init__()
        self.ui = Ui_SaveManager()
        self.ui.setupUi(self)


def main():
    widget = SaveManagerView()
    widget.show()
    return widget


if __name__ == "__main__":
    open_widget(main)
