import logging

from cider.core.save_load_manager import AutoSaveContent, SaveLoadManager
from cider.model.save_autosave_widget import SaveAutosaveModel

logger = logging.getLogger(__name__)


class LoadAutosaveModel(SaveAutosaveModel):
    def __init__(self, save_load_manager: SaveLoadManager) -> None:
        """
        Model for the LoadAutosaveWidget. Inherits from SaveAutosaveModel.
        :param save_load_manager: The save load manager class that will be used to load
         the settings.
        """
        super().__init__(save_load_manager)
        self.source_dir = (
            self.selected_machine
            if self.selected_machine_index
            else self.source_machines[0]
        )

        self.selected_machine_index = self.save_load_manager.get_selected_machine_index(
            extra_labels_offset=1
        )

        self.machine_to_save_to = self.save_load_manager.CURRENTLY_USED_SETTINGS

    @property
    def can_load(self):
        return self.save_load_manager.can_save_load

    @property
    def timestamps(self) -> list[str]:
        return self.save_load_manager.timestamps

    @timestamps.setter
    def timestamps(self, value: list[str]) -> None:
        self.save_load_manager.timestamps = value

    @property
    def selected_timestamp(self) -> str:
        return self.save_load_manager.timestamp

    @selected_timestamp.setter
    def selected_timestamp(self, value: str):
        self.save_load_manager.timestamp = value

    @property
    def changed_component_output(self) -> dict[str, list[AutoSaveContent]]:
        return self.save_load_manager.changed_component_output

    def load_settings(self) -> None:
        self.save_load_manager.load_components()
