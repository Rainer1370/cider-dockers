from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.save_load_manager import SaveLoadManager
from cider.model.load_autosave_widget import LoadAutosaveModel
from cider.model.save_autosave_widget import SaveAutosaveModel
from cider.model.save_load_setting_widget import SaveLoadSettingModel


class SaveManagerModel:
    """
    The Model for the AutoSaveManager this will handle creating all the save load
    manager models for the various
    autosave managers (one for saving, loading, and all settings).
    """

    def __init__(self, compose_manager: DockerComposeFileManager):
        """
        Initializes the model with the necessary information to run the save/load
        :param compose_manager: The manager which is used to get the existing
         machines
        """
        self.compose_manager = compose_manager

        save_manager = SaveLoadManager(self.compose_manager.config_manager)
        self.save_autosave_model = SaveAutosaveModel(save_manager)
        load_manager = SaveLoadManager(self.compose_manager.config_manager)
        self.load_autosave_model = LoadAutosaveModel(load_manager)
        setting_manager = SaveLoadManager(self.compose_manager.config_manager)
        self.setting_model = SaveLoadSettingModel(setting_manager)
