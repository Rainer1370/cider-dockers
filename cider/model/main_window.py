from pathlib import Path

from cider.core.config_io import ConfigIO
from cider.core.development_config import DevelopmentConfig, FeatureFlags
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.logger import set_up_logger
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.model.defect_file_creator import DefectFileCreatorModel
from cider.model.machine_component_editor import MachineComponentEditorModel
from cider.model.machine_configuration_editor import MachineConfigurationEditorModel
from cider.model.menu_bar import MenuBarModel
from cider.model.save_manager import SaveManagerModel
from cider.model.udev_rules_creator import UdevRulesCreatorModel


class MainWindowModel:
    """
    Model for the main window. It stores its sub-models.
    """

    def __init__(self) -> None:
        set_up_logger(__name__)

        self.config_io = ConfigIO()
        script_runner = ScriptAdapter(self.config_io)
        operate_machine = OperateMachine(script_runner)
        select_settings = MachineSelector(operate_machine)
        creator = MachineCreator(select_settings)

        compose_manager = DockerComposeFileManager(creator)

        development_config = DevelopmentConfig(self.config_io.constants)
        feature_flags = FeatureFlags(development_config)

        self.machine_component_editor = MachineComponentEditorModel(compose_manager)
        self.machine_config_editor = MachineConfigurationEditorModel(
            compose_manager, feature_flags
        )
        self.udev_rules_creator = UdevRulesCreatorModel()
        self.save_manager = SaveManagerModel(compose_manager)
        self.defect_file_creator = DefectFileCreatorModel(self.config_io.constants)

        self.menu_bar = MenuBarModel(creator)

    @property
    def cider_icon_path(self) -> Path:
        return self.config_io.constants.CIDER_ICON
