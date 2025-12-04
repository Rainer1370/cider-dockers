from functools import partial
from typing import Callable

from PySide6.QtCore import Signal
from PySide6.QtGui import QCursor, QEnterEvent, QMoveEvent
from PySide6.QtWidgets import (
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from cider.view.editing_finished_inputs import (
    EditingFinishedTextEdit,
    TextReturnLineEdit,
)
from cider.view.utils import make_layout, open_widget


class SettingEditor(QWidget):
    editing_finished_text = Signal(str)
    setting_name_changed = Signal(str, str)
    setting_value_changed = Signal(str, str)

    def __init__(
        self,
        parent: QWidget | None = None,
        is_multi_line: bool = False,
        is_machine_wide: bool = False,
    ):
        super().__init__(parent)
        self._is_machine_wide = is_machine_wide

        self.previous_setting_name = ""
        self.setting_name = self.get_setting_name()
        self.setting_value = self.get_value_input(is_multi_line)

        self.delete_button = self.get_delete_button()
        self.delete_button.clicked.connect(self.delete_self)

        self.setup_widget()

        self.set_callbacks()

    def set_callbacks(self) -> None:
        if self._is_machine_wide:
            self.setting_name.editing_finished_text.connect(
                self.on_setting_name_changed
            )

        self.set_setting_value_callback(self.on_setting_value_changed)

    def set_setting_value_callback(self, slot: Callable[[str], None]) -> None:
        if isinstance(self.setting_value, TextReturnLineEdit):
            self.setting_value.editing_finished_text.connect(slot)
        else:
            self.setting_value.editing_finished_text.connect(slot)

    def get_setting_name(self) -> QLabel | TextReturnLineEdit:
        """
        Returns a QLabel if the setting editor is machine wide, otherwise it returns a
        TextReturnLineEdit.
        """
        if self._is_machine_wide:
            return TextReturnLineEdit()
        return QLabel()

    @staticmethod
    def get_value_input(
        is_multi_line: bool,
    ) -> EditingFinishedTextEdit | TextReturnLineEdit:
        if is_multi_line:
            text_edit = EditingFinishedTextEdit()

            return text_edit
        return TextReturnLineEdit()

    @staticmethod
    def get_delete_button() -> QPushButton:
        """
        Returns a QPushButton that is used to delete the setting editor, this button has
        been set up to take up space even when it is not visible stopping constant
        resizes of the other widgets.
        :return: A QPushButton that is used to delete the setting editor.
        """
        delete_button = QPushButton()
        delete_button.setText("Delete")

        delete_button.setVisible(False)

        size_policy = delete_button.sizePolicy()
        size_policy.setRetainSizeWhenHidden(True)
        delete_button.setSizePolicy(size_policy)

        return delete_button

    @staticmethod
    def set_text(line_edit: QLineEdit | QTextEdit | QLabel, value: str) -> None:
        """
        Sets the value of the line edit without emitting any signals.
        :param line_edit: The line edit to set the value of.
        :param value: The value to set the line edit to.
        """
        line_edit.blockSignals(True)
        line_edit.setText(value)
        line_edit.blockSignals(False)

    def setup_widget(self) -> None:
        """
        Sets up the widget by adding the layout and the widgets.
        """
        layout = QGridLayout()
        name_layout = QVBoxLayout()
        name_layout.addWidget(self.setting_name)
        name_layout.addStretch(1)  # Add stretch to push the name to the top

        value_layout = QHBoxLayout()
        value_layout.addWidget(self.setting_value)
        value_layout.addWidget(self.delete_button)

        layout.addLayout(name_layout, 0, 0)
        layout.addLayout(value_layout, 0, 1)

        self.setLayout(layout)

    def update_delete_button_visibility(self) -> None:
        """
        Updates the visibility of the delete button based on the cursor position, if the
        cursor is within the object then we will show the delete button.
        """
        if not self._is_machine_wide:
            return
        cursor_pos = self.mapFromGlobal(QCursor.pos())
        if self.rect().contains(cursor_pos):
            self.delete_button.setVisible(True)
        else:
            self.delete_button.setVisible(False)

    def set_settings(self, setting_name: str, setting_value: str) -> None:
        """
        Sets the settings for the setting editor.
        :param setting_name: The name of the setting
        :param setting_value: The value of the setting
        """
        self.set_text(self.setting_name, setting_name)
        self.previous_setting_name = setting_name

        self.set_text(self.setting_value, setting_value)

    def enterEvent(self, event: QEnterEvent) -> None:
        super().enterEvent(event)
        self.update_delete_button_visibility()

    def leaveEvent(self, event: QEnterEvent) -> None:
        super().leaveEvent(event)
        self.update_delete_button_visibility()

    def moveEvent(self, event: QMoveEvent) -> None:
        super().moveEvent(event)
        self.update_delete_button_visibility()

    def on_setting_name_changed(self, setting_name: str) -> None:
        self.setting_name_changed.emit(self.previous_setting_name, setting_name)
        self.previous_setting_name = setting_name

    def on_setting_value_changed(self, setting_value: str) -> None:
        self.setting_value_changed.emit(self.setting_name.text(), setting_value)

    def delete_self(self) -> None:
        self.deleteLater()


class SettingManager(QWidget):
    setting_name_changed = Signal(str, str)
    setting_value_changed = Signal(str, str)

    def __init__(
        self,
        component_name: str,
        settings: dict[str, str] | None = None,
        parent: QWidget | None = None,
        is_machine_wide: bool = False,
    ):
        super().__init__(parent)
        self.component_name = component_name
        self._is_machine_wide = is_machine_wide

        self.single_line_add_button = self.get_add_button("➕")
        self.multi_line_add_button = self.get_add_button("➕")

        self.entries_layout = QVBoxLayout()
        self.multi_line_entries_layout = QVBoxLayout()

        self.setup_widget()

        if settings is not None:
            self.set_settings(settings)

        self.set_callbacks()

    def set_callbacks(self) -> None:
        """
        Sets up the callbacks for the widget.
        """
        self.multi_line_add_button.clicked.connect(
            partial(self.add_setting, None, None, True)
        )
        self.single_line_add_button.clicked.connect(
            partial(self.add_setting, None, None, False)
        )

    @staticmethod
    def get_add_button(*args, **kwargs) -> QPushButton:
        """
        Returns a QPushButton with the given args and kwargs.
        :param args: The arguments to pass to the QPushButton.
        :param kwargs: The keyword arguments to pass to the QPushButton.
        :return: The QPushButton with the given arguments and keyword arguments.
        """
        add_button = QPushButton(*args, **kwargs)
        add_button.setFixedSize(30, 30)  # Set the size to 30x30 pixels
        add_button.setStyleSheet("border-radius: 15px;")

        return add_button

    def update_add_button_visibility(self, is_visible: bool) -> None:
        """
        Updates the visibility of the add buttons based on the is_visible parameter.
        :param is_visible: A boolean to determine if the buttons should be visible.
        """
        self.single_line_add_button.setVisible(is_visible)
        self.multi_line_add_button.setVisible(is_visible)

    def setup_widget(self) -> None:
        """
        Sets up the widget by adding the scroll area and the layout.
        """
        self.update_add_button_visibility(self._is_machine_wide)

        # Single Line Entries
        entry_label = QLabel("Single Line Entries")
        single_line_add_layout = make_layout(
            QFormLayout(), entry_label, self.single_line_add_button
        )
        self.entries_layout.addLayout(single_line_add_layout)

        # Multi Line Entries
        multi_line_entry_label = QLabel("Multi Line Entries")
        multi_line_add_layout = make_layout(
            QFormLayout(), multi_line_entry_label, self.multi_line_add_button
        )
        self.multi_line_entries_layout.addLayout(multi_line_add_layout)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("QScrollArea { border: none; padding: 0px; }")

        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)

        component_group_box = QGroupBox(
            f"{self.component_name.upper()} - Environment Variables"
        )
        component_group_box_layout = QVBoxLayout(component_group_box)
        component_group_box_layout.addLayout(self.entries_layout)
        component_group_box_layout.addLayout(self.multi_line_entries_layout)

        # Main Scroll Layout Setup
        scroll_layout.addWidget(component_group_box)
        scroll_layout.addStretch(1)

        scroll_area.setWidget(scroll_content)

        layout = QVBoxLayout()
        layout.addWidget(scroll_area)

        self.setLayout(layout)

    def get_setting_editor(self, is_multi_line: bool) -> SettingEditor:
        """
        Returns a setting editor with the given is_multi_line parameter.
        :param is_multi_line: A boolean to determine if the setting editor should be
        multi-line or not.
        :return: The setting editor with the given is_multi_line parameter.
        """
        setting_editor = SettingEditor(
            is_multi_line=is_multi_line, is_machine_wide=self._is_machine_wide
        )
        setting_editor.setting_name_changed.connect(self.setting_name_changed.emit)
        setting_editor.setting_value_changed.connect(self.setting_value_changed.emit)

        return setting_editor

    def set_settings(self, settings: dict[str, str]) -> None:
        """
        Sets the settings for the setting manager.
        :param settings: The settings to set.
        """
        for setting_name, setting_value in settings.items():
            if "\n" in setting_value:
                self.add_setting(setting_name, setting_value, is_multi_line=True)
            else:
                self.add_setting(setting_name, setting_value)

    def add_setting(
        self,
        setting_name: str | None = None,
        setting_value: str | None = None,
        is_multi_line: bool = False,
    ) -> None:
        """
        Add a setting to the list of settings to be displayed.
        :param setting_name: The name of the setting or None if no name is provided.
        :param setting_value: The value of the setting or None if no value is provided.
        :param is_multi_line: A boolean to determine if the setting should be multi-line
         or not.
        """
        setting = self.get_setting_editor(is_multi_line)

        if setting_name:
            setting.set_settings(setting_name, setting_value)

        if is_multi_line:
            self.multi_line_entries_layout.addWidget(setting)
        else:
            self.entries_layout.addWidget(setting)


def main() -> SettingManager:
    view = SettingManager("pxm1", is_machine_wide=True)
    view.add_setting()
    view.add_setting(is_multi_line=True)
    view.show()
    return view


if __name__ == "__main__":
    open_widget(main)
