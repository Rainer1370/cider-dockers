from dataclasses import dataclass

from cider.core.component_creator import ComponentCreationData, ComponentCreator
from cider.core.config_io import ConfigIO
from cider.core.development_config import FeatureFlags
from cider.core.docker_component import DockerComponent
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.model.component_creator import ComponentCreatorModel
from cider.model.machine_creator import MachineCreatorModel


@dataclass
class ComponentEnvironmentVars:
    """
    Dataclass to store the environment variables for a component. The settings are
    stored in a dictionary with the format:
    {
        "setting_name": "setting_value",
        ...
    }
    """

    name: str
    environment_variables: dict[str, str]
    is_machine_wide: bool = False


class ConfigEditorModel:
    _MACHINE_WIDE_SETTINGS = "Machine Wide"

    def __init__(
        self, compose_manager: DockerComposeFileManager, feature_flags: FeatureFlags
    ) -> None:
        self.compose_manager = compose_manager
        self.feature_flags = feature_flags

        self.machine_creator_model = MachineCreatorModel(self.machine_creator)

        component = ComponentCreationData("", self.compose_manager.constants, "")
        creator = ComponentCreator(
            component, self.compose_manager.config_manager.config_io
        )
        self.component_creator = ComponentCreatorModel(creator)

        self.settings = self.get_settings()

    @property
    def machine_creator(self) -> MachineCreator:
        return self.compose_manager.config_manager

    @property
    def current_components(self) -> list[DockerComponent]:
        return self.compose_manager.current_components

    def get_settings(self) -> list[ComponentEnvironmentVars]:
        """
        Gets the settings for the current components.
        :return: A dictionary containing the settings for the current components.
         With the format:
            {
                "component_name": {
                    "setting_name": "setting_value",
                    ...
                },
                ...
            }
        """
        settings = []
        for component in self.current_components:
            if self.feature_flags.is_dev_mode:
                environment_variables = component.all_environment_variables
            else:
                environment_variables = component.modifiable_environment_variables

            if environment_variables:
                settings.append(
                    ComponentEnvironmentVars(component.name, environment_variables)
                )

        unique_settings = self.get_unique_settings(settings)
        settings.append(unique_settings)

        return settings

    def get_unique_settings(
        self, components: list[ComponentEnvironmentVars]
    ) -> ComponentEnvironmentVars:
        """
        Gets the unique settings for the current components.
        :return: A dictionary containing the unique settings for the current components.
         With the format:
            {
                "setting_name": "setting_value",
                ...
            }
        """
        component_setting_keys = set()
        for component in components:
            component_setting_keys.update(component.environment_variables.keys())

        all_setting_keys = set(self.machine_creator.settings.keys())

        unique_keys = all_setting_keys - component_setting_keys

        unique_settings = {}
        for key in unique_keys:
            unique_settings[key] = self.machine_creator.settings[key]

        unique_settings = ComponentEnvironmentVars(
            self._MACHINE_WIDE_SETTINGS, unique_settings, is_machine_wide=True
        )

        return unique_settings

    def set_setting_name(
        self, previous_setting_name: str, new_setting_name: str
    ) -> None:
        """
        Set the name of the setting.
        :param previous_setting_name: The previous name of the setting
        :param new_setting_name: The new name of the setting
        """
        if new_setting_name == previous_setting_name:
            return

        self.machine_creator.set_new_setting_name(
            new_setting_name, previous_setting_name
        )
        self.machine_creator.save_config()

    def set_setting_value(self, setting_name: str, setting_value: str) -> None:
        """
        Set the value of the setting. Doesn't update the value if it is the same as
        the default value in the machine environment.
        :param setting_name: The name of the setting
        :param setting_value: The value of the setting
        """
        write_config = self.machine_creator.set_new_setting_value(
            setting_name, setting_value
        )

        if write_config:
            self.machine_creator.save_config()

    def update_settings(self) -> None:
        """
        Update the settings in the model for the current machine.
        """
        self.settings = self.get_settings()


def main() -> None:
    config_io = ConfigIO()
    script_runner = ScriptAdapter(config_io)

    docker_manager = OperateMachine(script_runner)
    machine_selector = MachineSelector(docker_manager)
    machine_creator = MachineCreator(machine_selector)

    compose_manager = DockerComposeFileManager(machine_creator)
    model = ConfigEditorModel(compose_manager)
    print(model.machine_creator.serial_number, "\n")
    for component in model.settings:
        if component.environment_variables:
            print(f"Component: {component.name}")
            for setting, value in component.environment_variables.items():
                if "\n" in value:
                    print("multiline")
                print(f"    {setting}: {value}")
            print()


if __name__ == "__main__":
    main()
