import logging
import traceback

from cider.controller.defect_file_creator import DefectFileCreatorController
from cider.controller.machine_component_editor import MachineComponentEditorController
from cider.controller.machine_configuration_editor import (
    MachineConfigurationEditorController,
)
from cider.controller.menu_bar import MenuBarController
from cider.controller.save_manager import SaveManagerController
from cider.controller.udev_rules_creator import UdevRulesCreatorController
from cider.model.main_window import MainWindowModel
from cider.view.main_window import MainWindowView
from cider.view.utils import open_widget

logger = logging.getLogger(__name__)


class MainWindowController:
    """
    Controller for the main window. It handles the interactions between the model
    and view and stores its sub-controllers.
    """

    def __init__(self, model: MainWindowModel, view: MainWindowView) -> None:
        super().__init__()
        self.model = model
        self.view = view

        self.view.set_window_icon(self.model.cider_icon_path)

        self.machine_component_editor = MachineComponentEditorController(
            self.model.machine_component_editor, self.view.ui.machine_component_editor
        )
        self.machine_config_editor = MachineConfigurationEditorController(
            self.model.machine_config_editor, self.view.ui.machine_config_editor
        )
        self.udev_rules_creator = UdevRulesCreatorController(
            self.model.udev_rules_creator, self.view.ui.udev_rules_creator
        )
        self.save_manager = SaveManagerController(
            self.model.save_manager, self.view.ui.save_manager
        )
        self.defect_file_creator = DefectFileCreatorController(
            self.model.defect_file_creator, self.view.ui.defect_file_creator
        )

        self.menu_bar = MenuBarController(self.model.menu_bar, self.view.menu_bar)


def main():
    test_view = MainWindowView()
    test_model = MainWindowModel()
    controller = MainWindowController(test_model, test_view)
    controller.view.show()
    return controller


if __name__ == "__main__":
    try:
        open_widget(main)
    except Exception as e:
        logger.error(e)
        traceback.print_exc()
