from cider.core.save_load_manager import AutoSaveContent, SaveLoadManager


class SaveLoadSettingModel:
    def __init__(self, save_load_manager: SaveLoadManager) -> None:
        self.save_load_manager = save_load_manager

        self.save_load_manager.source_dir = (
            self.save_load_manager.CURRENTLY_USED_SETTINGS
        )
        self.machine_to_save_to = self.selected_machine

        self.will_save_ip_address = False
        self.will_save_os_version = False
        self.will_save_usb_rules = False
        self.will_save_all_components = False

    @property
    def currently_used_settings(self) -> str:
        return self.save_load_manager.CURRENTLY_USED_SETTINGS

    @property
    def selected_machine(self) -> str:
        return self.save_load_manager.selected_machine

    @property
    def existing_machines(self) -> list[str]:
        return self.save_load_manager.existing_machines

    @property
    def source_dir(self) -> str:
        return self.save_load_manager.source_dir

    @source_dir.setter
    def source_dir(self, value: str) -> None:
        self.save_load_manager.source_dir = value

    @property
    def machine_to_save_to(self) -> str:
        return self.save_load_manager.machine_to_save_to

    @machine_to_save_to.setter
    def machine_to_save_to(self, value: str):
        self.save_load_manager.machine_to_save_to = value

    @property
    def changed_component_output(self) -> dict[str, list[AutoSaveContent]]:
        return self.save_load_manager.changed_component_output

    def save_settings(self) -> None:
        """
        Saves the settings that the user has selected. Also sets the source
        directory/machine and the machine to save to, ensure they are correctly set up.
        for the save.
        """

        if self.will_save_ip_address:
            self.save_load_manager.save_network_settings()

        if self.will_save_os_version:
            self.save_load_manager.save_os_version()

        if self.will_save_usb_rules:
            self.save_load_manager.save_usb_settings()

        if self.will_save_all_components:
            self.save_load_manager.save_components()

    def can_load(self) -> bool:
        """
        A boolean that represents if the user can load the settings.
        :return: A boolean that represents if the user can load the settings.
        """
        return not self.will_save_ip_address and not self.will_save_os_version

    def load_settings(self) -> None:
        """
        Loads the settings that the user has selected. Also sets the source and machine
        to save to facilitate the load, this will reset the source and machine to
        save to after the load has finished.
        """
        if self.will_save_all_components:
            # Set the correct source and machine to save to.
            self.source_dir = self.machine_to_save_to
            self.machine_to_save_to = self.currently_used_settings

            self.save_load_manager.load_components()

            # Reset the source and machine to save to for the changed component output.
            self.machine_to_save_to = self.source_dir
            self.source_dir = self.currently_used_settings

        if self.will_save_usb_rules:
            self.save_load_manager.load_usb_settings()
