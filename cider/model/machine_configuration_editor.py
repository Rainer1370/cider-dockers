from cider.core.development_config import FeatureFlags
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.utils.event import Event
from cider.model.component_list_manager import ComponentListManagerModel
from cider.model.config_editor import ConfigEditorModel


class MachineConfigurationEditorModel:
    def __init__(
        self, compose_manager: DockerComposeFileManager, feature_flags: FeatureFlags
    ) -> None:
        self.compose_manager = compose_manager
        self.config_editor = ConfigEditorModel(compose_manager, feature_flags)
        self.component_list_manager = ComponentListManagerModel(
            compose_manager, feature_flags
        )

    @property
    def component_change_started_event(self) -> Event:
        return self.compose_manager.components_change_started_event

    @property
    def component_change_finished_event(self) -> Event:
        return self.compose_manager.components_change_finished_event
