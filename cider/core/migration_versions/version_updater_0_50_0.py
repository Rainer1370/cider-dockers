from pathlib import Path

from cider.core.constants import ComponentType, DockerServiceInfo
from cider.core.machine_file_migrator import MachineFileMigrator
from cider.core.migration_versions.base_updater import AbstractVersionUpdater
from cider.core.version_constants.version_constants_0_50_0 import (
    VersionConstants_0_50_0,
)
from cider.core.version_constants.version_constants_1_0_0 import VersionConstants_1_0_0
from cider.core.version_handler import MachineVersionInfo


class VersionUpdater_0_50_0(AbstractVersionUpdater):
    def __init__(
        self,
        machine_file_migrator: MachineFileMigrator,
        machine_version_data: MachineVersionInfo,
        root_path: Path | None = None,
        is_final_machine: bool = False,
    ):
        super().__init__(
            machine_file_migrator, machine_version_data, root_path, is_final_machine
        )

    @property
    def current_version(self) -> VersionConstants_0_50_0:
        return VersionConstants_0_50_0(self.root_path)

    @property
    def next_version(self) -> VersionConstants_1_0_0:
        return VersionConstants_1_0_0(self.root_path)

    # ------- General Methods -------
    def get_machine_alias(self, serial_number: str) -> str:
        """
        Gets the $MACHINE value for a machine which can be different from its actual
        serial number, hence the alias.
        :param serial_number: The serial number of the machine.
        :return: The alias of the machine.
        """
        settings = self.config_io.get_machine_environment(
            serial_number, self.current_version
        )

        machine_alias = settings.get("MACHINE", serial_number)
        return machine_alias

    def get_machine_compose_file_path(self, machine_name: str) -> Path:
        """
        Gets the compose file path for a machine.
        :param machine_name: The name of the machine.
        :return: The path to the machine's compose file.
        """
        machine_alias = self.get_machine_alias(machine_name)

        return self.current_version.get_machine_compose_file_path(machine_alias)

    def get_machine_service_file_path(self, machine_name: str) -> Path:
        """
        Gets the service file path for a machine.
        :param machine_name: The name of the machine.
        :return: The path to the machine's service file.
        """
        machine_alias = self.get_machine_alias(machine_name)

        return self.current_version.get_machine_service_file_path(machine_alias)

    # ------- Update Methods -------
    def migrate_hdf5_files(self) -> None:
        """
        Migrates the hdf5 files to the new location
        """
        source_path = self.current_version.COMPONENTS_FOLDER
        next_version_path = self.next_version.HDF5_FOLDER

        machine_compose_path = self.get_machine_compose_file_path(self.machine_name)

        self.machine_file_migrator.migrate_hdf5_files(
            machine_compose_path,
            source_path,
            next_version_path,
            self.next_version.hdf5_variation_dict,
        )

    def migrate_defect_files(self) -> None:
        """
        Migrates the defect files to the new location
        """
        source_path = self.current_version.COMPONENTS_FOLDER
        next_version_path = self.next_version.DEFECTS_FOLDER

        machine_compose_path = self.get_machine_compose_file_path(self.machine_name)

        self.machine_file_migrator.migrate_defect_files(
            machine_compose_path,
            source_path,
            next_version_path,
            self.next_version.defect_variation_dict,
        )

    def migrate_leftover_defect_files(self) -> None:
        """
        Migrates the leftover defect files to the new location. This is to avoid
        missing bind mounts as the only TUCSEN Defect file isn't used currently.
        """
        leftover_defects = {"tucsen": "KBSA06324011"}
        for service, leftover_defect in leftover_defects.items():
            folder_paths = list(
                self.current_version.COMPONENTS_FOLDER.rglob(
                    f"{service}/**/{leftover_defect}"
                )
            )
            assert len(folder_paths) <= 1, f"Multiple folders found for {service}."

            for folder_path in folder_paths:
                if folder_path.exists():
                    component = ComponentType(service)
                    assert (
                        ComponentType is not None
                    ), f"'{service}' isn't a component type."

                    destination_path = self.next_version.get_defect_file_folder(
                        component, leftover_defect
                    )

                    self.machine_file_migrator.copy_file(folder_path, destination_path)

    def migrate_machine_variations(self) -> None:
        """
        Migrates the machine variations folders to the new location
        """
        compose_file_path = self.get_machine_compose_file_path(self.machine_name)

        machine_settings_dst = self.next_version.get_machine_components_folder(
            self.machine_name
        )

        self.machine_file_migrator.migrate_machine_variation_settings(
            compose_file_path, machine_settings_dst
        )

    def migrate_compose_files(self) -> None:
        """
        Migrates the compose files to the new location
        """
        compose_file_path = self.get_machine_compose_file_path(self.machine_name)
        new_compose_file_path = self.next_version.get_machine_compose_file_path(
            self.machine_name
        )

        self.machine_file_migrator.migrate_machine_compose_file(
            compose_file_path,
            new_compose_file_path,
            relative_path_source_location=new_compose_file_path,
        )

    def migrate_save_folder(self) -> None:
        """
        Migrates the save folder to the new location
        """
        save_folder = self.current_version.get_system_save_folder(self.machine_name)
        save_dst = self.next_version.get_system_save_folder(self.machine_name)

        self.machine_file_migrator.migrate_machine_save_files(save_folder, save_dst)

    def migrate_service_file(self) -> None:
        """
        Migrates the machine service files to the new location
        """
        machine_service_folder = self.get_machine_service_file_path(self.machine_name)
        machine_service_dst = self.next_version.get_machine_service_file_path(
            self.machine_name
        )

        self.machine_file_migrator.migrate_machine_service_files(
            machine_service_folder, machine_service_dst
        )

    def migrate_config_file(self) -> None:
        """
        Migrates the machine config file to the new location
        """
        config_file_path = self.current_version.get_config_file_path(self.machine_name)
        config_dst = self.next_version.get_config_file_path(self.machine_name)

        self.machine_file_migrator.migrate_machine_config_files(
            config_file_path, config_dst
        )

    def migrate_base_machine_files(self, skip_base_files: bool = False) -> None:
        """
        Migrates the base machine files to the new location
        :param skip_base_files: A boolean indicating whether to skip base files like,
         Docker_env.list or compose.base_machine.yml, will delete these items
         from the repository afterward.
        """
        base_machine_dir = self.current_version.get_base_machine_dir()
        new_base_machine_dir = self.next_version.get_base_machine_dir()

        base_compose_files = list(
            base_machine_dir.glob(self.current_version.BASE_MACHINE_GLOB)
        )

        if skip_base_files:
            self.machine_file_migrator.files_to_remove.update(base_compose_files)
            return

        self.machine_file_migrator.migrate_base_machine_files(
            base_compose_files,
            new_base_machine_dir,
            relative_path_source_location=new_base_machine_dir,
        )

    def migrate_common_setting_file(self, skip_base_files: bool = False) -> None:
        """
        Migrates the common settings file to the new location
        :param: skip_base_files: A boolean indicating whether to skip base files like,
         Docker_env.list or compose.base_machine.yml, will delete these items
         from the repository afterward.
        """
        common_settings_file = self.current_version.common_settings_file
        common_settings_dst = self.next_version.common_settings_file

        if skip_base_files:
            self.machine_file_migrator.files_to_remove.add(common_settings_file)
            return

        self.machine_file_migrator.migrate_common_settings_file(
            common_settings_file, common_settings_dst
        )

    def update(self, skip_base_files: bool = False) -> None:
        self.machine_file_migrator.adds_machine_serial_to_config(
            self.machine_version_data
        )

        self.migrate_hdf5_files()
        self.migrate_defect_files()

        self.migrate_machine_variations()
        self.migrate_compose_files()
        self.migrate_save_folder()
        self.migrate_service_file()
        self.migrate_config_file()

        self.update_machine_version_number(self.machine_version_data)

        if self.is_final_machine:
            self.migrate_leftover_defect_files()
            self.migrate_base_machine_files(skip_base_files)
            self.migrate_common_setting_file(skip_base_files)

            self.update_component_compose_files()

    def update_variation_mounts(self) -> None:
        """
        Updates the variation mounts in the components compose files to the new
        location.
        """
        new_bind_mount_root = self.constants.convert_path_to_string(
            self.next_version.DEFAULT_COMPONENT_BIND_MOUNT_ROOT
        )
        self.machine_file_migrator.update_compose_bind_mounts(new_bind_mount_root)

    def update_current_machine_env_file(self) -> None:
        """
        Updates the current machine env file in the components compose files to the new
        location.
        """
        old_path_stem = self.current_version.CURRENT_CONFIG_STEM
        new_path = self.constants.convert_path_to_string(
            self.next_version.SELECTED_MACHINE_FILE
        )
        components_folder = self.current_version.COMPONENTS_FOLDER

        self.machine_file_migrator.replace_text_in_files(
            old_path_stem, new_path, components_folder
        )

        root_folder = self.next_version.MACHINE_SETTINGS_FOLDER

        # Update the service file sources
        self.machine_file_migrator.replace_text_in_files(
            old_path_stem,
            new_path,
            root_folder,
            file_extension=".sh",
        )

    def update_base_environment_env_file(self) -> None:
        """
        Updates the base environment env file in components compose files to the new
        location.
        """
        old_path_stem = self.current_version.BASE_ENVIRONMENT_STEM
        new_path = self.constants.convert_path_to_string(
            self.next_version.common_settings_file
        )
        components_folder = self.current_version.COMPONENTS_FOLDER

        self.machine_file_migrator.replace_text_in_files(
            old_path_stem, new_path, components_folder
        )

        root_folder = self.next_version.MACHINE_SETTINGS_FOLDER

        # Update the service file sources
        self.machine_file_migrator.replace_text_in_files(
            old_path_stem,
            new_path,
            root_folder,
            file_extension=".sh",
        )

    def update_build_context(self) -> None:
        """
        Updates the build contexts with the right path based on the version.
        """
        new_path = self.next_version.DEFAULT_COMPONENT_BIND_MOUNT_ROOT
        component_folder = self.next_version.COMPONENTS_FOLDER

        self.machine_file_migrator.update_build_contexts(new_path, component_folder)

    def update_service_bind_mounts(
        self, component_info_dict: dict[str, DockerServiceInfo]
    ) -> None:
        for component_info in component_info_dict.values():
            old_path = component_info.bind_mount_update_stem
            new_path = component_info.new_bind_mount_path

            self.machine_file_migrator.replace_text_in_files(
                old_path, new_path, self.current_version.COMPONENTS_FOLDER
            )

            self.manager.update_node(component_info.service_name)

    def update_hdf5_bind_mounts(self) -> None:
        self.update_service_bind_mounts(self.next_version.hdf5_variation_dict)

    def update_defect_bind_mounts(self) -> None:
        self.update_service_bind_mounts(self.next_version.defect_variation_dict)

    def update_component_compose_files(self) -> None:
        """
        Updates the machine components definitions to the next version.
        """
        self.update_current_machine_env_file()
        self.update_base_environment_env_file()
        self.update_variation_mounts()
        self.update_build_context()
        self.update_hdf5_bind_mounts()
        self.update_defect_bind_mounts()

    # ------- Post update functions -------

    def post_update(self, is_final_machine: bool) -> None:
        pass
