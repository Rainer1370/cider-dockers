from PySide6.QtCore import Signal
from PySide6.QtWidgets import QWidget

from cider.model.config_editor import ComponentEnvironmentVars
from cider.ui.config_editor import Ui_ConfigEditor
from cider.view.setting_editor import SettingManager
from cider.view.utils import open_widget


class ConfigEditorView(QWidget):
    setting_name_changed = Signal(str, str)
    setting_value_changed = Signal(str, str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.ui = Ui_ConfigEditor()
        self.ui.setupUi(self)

        self.clear_machine_editor_tabs()

    def clear_machine_editor_tabs(self) -> None:
        """
        Clear the tabs in the machine editor.
        """
        self.ui.machine_editor_tabs.clear()

    def set_settings(self, components: list[ComponentEnvironmentVars]) -> None:
        """
        Add the environment variables tab to the machine editor.
        """
        self.clear_machine_editor_tabs()

        for component in components:
            setting_manager = SettingManager(
                component.name,
                component.environment_variables,
                is_machine_wide=component.is_machine_wide,
            )
            setting_manager.setting_name_changed.connect(self.setting_name_changed)
            setting_manager.setting_value_changed.connect(self.setting_value_changed)

            self.ui.machine_editor_tabs.addTab(
                setting_manager, component.name.capitalize()
            )


def main() -> ConfigEditorView:
    config_editor = ConfigEditorView()
    config_editor.show()
    return config_editor


if __name__ == "__main__":
    open_widget(main)
