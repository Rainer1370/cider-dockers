from cider.controller.load_autosave_widget import LoadAutosaveController
from cider.controller.save_autosave_widget import SaveAutosaveController
from cider.controller.save_load_setting_widget import SaveSettingController
from cider.model.save_manager import SaveManagerModel
from cider.view.save_manager import SaveManagerView


class SaveManagerController:
    """
    The controller for the Container widget holding the various
    autosave managers (one for saving, loading, and all settings).
    """

    def __init__(self, model: SaveManagerModel, view: SaveManagerView):
        self.view = view
        self.model = model

        self.save_autosave = SaveAutosaveController(
            self.model.save_autosave_model, self.view.ui.save_autosave_widget
        )
        self.load_autosave = LoadAutosaveController(
            self.model.load_autosave_model, self.view.ui.load_autosave_widget
        )
        self.save_load_setting = SaveSettingController(
            self.model.setting_model, self.view.ui.save_load_settings_widget
        )
