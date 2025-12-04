import logging

from cider.core.save_load_manager import AutoSaveContent, SaveLoadData, SaveLoadManager

logger = logging.getLogger(__name__)


class SaveAutosaveModel:
    def __init__(self, save_load_manager: SaveLoadManager):
        self.save_load_manager = save_load_manager

        self._components: list[str] = []
        self.source_dir = self.save_load_manager.CURRENTLY_USED_SETTINGS

        self.machine_to_save_to = self.get_machine_to_save_to()
        self.selected_machine_index = (
            self.save_load_manager.get_selected_machine_index()
        )

    @property
    def can_save(self) -> bool:
        return self.save_load_manager.can_save_load

    @property
    def save_data(self) -> SaveLoadData:
        return self.save_load_manager.save_load_data

    @property
    def current_components(self) -> list[str]:
        return self.save_load_manager.current_components

    @current_components.setter
    def current_components(self, value: list[str]) -> None:
        """
        Sets the list of valid components for the current source directory/machine and
        machine to save to. Clears valid files if the user can't save. Keeps track if
        the user is able to save or not.
        :param value: A list of components that are exist for both the source and
        machine to save to.
        """
        self.save_load_manager.current_components = value

    @property
    def source_machines(self) -> list[str]:
        return self.save_load_manager.source_machines

    @property
    def save_machines(self) -> list[str]:
        return self.save_load_manager.existing_machines

    @property
    def selected_machine(self) -> str:
        return self.save_load_manager.selected_machine

    @property
    def source_dir(self) -> str | None:
        return self.save_load_manager.source_dir

    @source_dir.setter
    def source_dir(self, value: str) -> None:
        """
        Sets the source directory/machine and updates the components and the save files
        based off the source and the machine to save to
        :param value: The source directory/machine.
        """
        self.save_load_manager.source_dir = value

    @property
    def machine_to_save_to(self) -> str | None:
        return self.save_load_manager.machine_to_save_to

    @machine_to_save_to.setter
    def machine_to_save_to(self, value: str) -> None:
        """
        Sets the machine to save to and updates the components based off of the save
        file source and the machine to save to.
        :param value: The machine to save to serial/name
        """
        self.save_load_manager.machine_to_save_to = value

    @property
    def component(self) -> str | None:
        return self.save_load_manager.component

    @component.setter
    def component(self, value: str) -> None:
        """
        Sets the Selected Component and updates the save files based on the valid save
        files available for that component.
        :param value: The name of the selected component.
        """
        self.save_load_manager.component = value

    @property
    def changed_component_output(self) -> dict[str, list[AutoSaveContent]]:
        return self.save_load_manager.changed_component_output

    @property
    def files_to_save(self) -> set[str] | None:
        return self.save_load_manager.files_to_save

    @files_to_save.setter
    def files_to_save(self, value: set) -> None:
        """
        Sets the files to be saved.
        :param value: A set which contains files to be saved.
        """
        self.save_load_manager.files_to_save = value

    def get_machine_to_save_to(self) -> str:
        """
        Gets the machine to save to. If the machine to save to is not set, it will
        return the first machine in the save machines list otherwise it doesn't select
        anything.
        :return: The machine to save to or an empty string if no machines exist with
         save files.
        """
        if self.machine_to_save_to:
            return self.machine_to_save_to
        else:
            if self.save_machines:
                return self.save_machines[0]
            else:
                return ""

    def files_to_save_checked(self, checked: bool, file_name: str) -> None:
        """
        Adds or removes the file that was checked from the files to save set
        :param checked: Whether the file is checked or not.
        :param file_name: The file to add or remove.
        """
        files_to_save = self.files_to_save.copy()

        if checked:
            files_to_save.add(file_name)
        else:
            files_to_save.remove(file_name)

        self.files_to_save = files_to_save

    def save_settings(self) -> None:
        """
        Saves the settings with the currently selected settings in the save_data
        dataclass.
        """
        self.save_load_manager.save_components()
