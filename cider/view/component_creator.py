from typing import Callable

from PySide6.QtWidgets import QWidget

from cider.ui.component_creator import Ui_ComponentCreator


class ComponentCreatorView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.ui = Ui_ComponentCreator()
        self.ui.setupUi(self)

    # Callbacks
    def on_name_changed(self, slot: Callable[[str], None]) -> None:
        """
        Update the name of the component.
        """
        self.ui.name.editing_finished_text.connect(slot)

    def on_boot_path_changed(self, slot: Callable[[str], None]) -> None:
        """
        Update the boot path of the component.
        """
        self.ui.boot_path.editing_finished_text.connect(slot)

    def on_create_clicked(self, slot: Callable[[], None]) -> None:
        """
        Create the component.
        """
        self.ui.create_button.clicked.connect(slot)

    def on_remove_clicked(self, slot: Callable[[], None]) -> None:
        """
        Undo the component creation.
        """
        self.ui.remove_button.clicked.connect(slot)

    # Methods
    def set_enable_for_create_button(self, enable: bool) -> None:
        """
        Enable the buttons.
        """
        self.ui.create_button.setEnabled(enable)

    def set_name(self, name: str) -> None:
        """
        Set the name of the component.
        """
        self.ui.name.setText(name)

    def set_boot_path(self, boot_path: str) -> None:
        """
        Set the boot path of the component.
        :param boot_path: Docker path to the parent of the IOC's st.cmd file.
        """
        self.ui.boot_path.setText(boot_path)
