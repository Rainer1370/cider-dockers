import logging
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import DefaultDict

import yaml
from dotenv import dotenv_values

from cider.core.config_io import ConfigIO
from cider.core.constants import BasePathConstants, DockerServiceInfo
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.logger import set_up_logger
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.save_load_manager import SaveLoadManager
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.core.version_constants.base_version_constants import VersionConstants
from cider.core.version_handler import MachineVersionInfo
from cider.core.yaml_parser import MachineInfo, YamlParser
from cider.core.yaml_reader import YamlReader
from cider.core.yml_docker_component import YmlDockerComponent

logger = logging.getLogger(__name__)


class MachineFileMigrator:
    _ignored_directories = ["/common/", "/gen2/"]

    def __init__(
        self, manager: DockerComposeFileManager, current_machine: MachineVersionInfo
    ) -> None:
        self.manager = manager
        self.save_load_manager = SaveLoadManager(self.config_manager)

        self.files_to_remove: set[Path] = set()
        self.current_machine = current_machine
        self.current_version_constants: VersionConstants | None = None

    @property
    def config_manager(self) -> MachineCreator:
        return self.manager.config_manager

    @property
    def config_io(self) -> ConfigIO:
        return self.manager.config_manager.config_io

    @property
    def constants(self) -> BasePathConstants:
        return self.manager.constants

    @property
    def current_machine_name(self) -> str:
        return self.current_machine.machine_name

    @property
    def current_machine_config(self) -> Path:
        return self.current_machine.machine_config_path

    @current_machine_config.setter
    def current_machine_config(self, value: Path) -> None:
        self.current_machine.machine_config_path = value

    @property
    def version_number(self) -> str:
        return self.current_machine.version_number

    @property
    def yaml_parser(self) -> YamlParser:
        return self.manager.dependency_graph.yaml_parser

    @property
    def yaml_reader(self) -> YamlReader:
        return self.yaml_parser.yaml_reader

    @property
    def variation_path_dict(self) -> DefaultDict[str, list[str]]:
        return self.current_version_constants.variation_path_dict

    @staticmethod
    def get_variation_variables(machine_config: dict[str, str]) -> set[str]:
        """
        Gets the variation variables from the given machine config.
        :param machine_config: The machine config to get the variation variables from.
        :return: The variation variables and their values.
        """
        variation_variables = {
            key for key in machine_config.keys() if "VARIATION" in key
        }
        extra_variation_variables = ["QD_SETTINGS", "MACHINE", "MACHINE_SERIAL"]

        variation_variables.update(extra_variation_variables)

        return variation_variables

    def is_variation_bind_mount(
        self, bind_mount: str, machine_variations: set[str]
    ) -> bool:
        """
        Checks if a bind mount has a variation in the bind mount or not by checking
         if it uses any of the machine variations.
        :param bind_mount: The bind mount to check.
        :param machine_variations: The machine variations to check against.
        :return: A boolean indicating if the bind mount has a variation in the
         bind mount or not.
        """
        return any(
            variation in machine_variations
            for variation in self.config_manager.find_environment_variables(
                bind_mount, strip_dollar_sign=True
            )
        )

    def remove_modified_files(self) -> None:
        """
        Remove any modified files from the old location. With some exceptions, like if
        it's a common folder in which case we want to keep.
        """
        for file in self.files_to_remove:
            if any(directory in str(file) for directory in self._ignored_directories):
                logger.info(
                    f"Skipping removing '{file}' because it's an ignored directory."
                )
                continue

            if file.exists():
                if file.is_dir():
                    shutil.rmtree(file)
                else:
                    file.unlink()
                if not any(file.parent.iterdir()):
                    file.parent.rmdir()
            else:
                logger.info(f"Skipping removing '{file}' because it doesn't exist.")

        self.files_to_remove.clear()

    def migrate_machine_variation_settings(
        self, compose_file_path: Path, destination_path: Path
    ) -> None:
        """
        Moves the component variation folders from the parsed compose file to the
        destination path.
        :param compose_file_path: The compose file path to read the bind mounts from.
        :param destination_path: The destination path to move the machine settings to.
        """
        destination_path.parent.mkdir(parents=True, exist_ok=True)

        settings = self.config_io.get_machine_environment(
            self.current_machine_name, self.current_version_constants
        )

        machine_definition = self.yaml_parser.get_compose_file_definition(
            compose_file_path, machine_settings=settings, is_machine_file=True
        )

        for service_name, service_definition in machine_definition.nodes.items():
            standard_service_name = service_definition.standard_container_name

            variation_paths = self.variation_path_dict[service_name]
            component_path = destination_path / standard_service_name

            for variation in variation_paths:
                evaluated_path = self.config_io.evaluate_variables(variation, settings)

                evaluated_variation = Path(evaluated_path)

                variation_destination = component_path / evaluated_variation.name

                self.copy_file(evaluated_variation, variation_destination)

    def update_compose_bind_mounts(self, new_bind_mount_root: str) -> None:
        """
        Updates the bind mounts in the compose files to point to the new location of
        the bind mounts.
        :param new_bind_mount_root: The new bind mount root to show where the component
         variation files are located.
        """
        variation_variables = set(
            self.get_variation_variables(self.config_manager.combined_settings)
        )

        for compose_file in self.constants.COMPONENTS_FOLDER.rglob("*.yml"):
            base_content = compose_file.read_text()
            content = yaml.safe_load(base_content)
            services = content.get("services", {})

            modified_bind_mounts: list[BindMountInfo] = []

            for service_name, service_definition in services.items():
                bind_mounts = service_definition.get("volumes", [])

                for bind_mount_info in bind_mounts:
                    bind_mount_source = bind_mount_info.split(":")[0]
                    bind_mount_variables = set(
                        self.config_manager.find_environment_variables(
                            bind_mount_source, strip_dollar_sign=True
                        )
                    )
                    if bind_mount_variables.intersection(variation_variables):
                        standard_service_name = (
                            YmlDockerComponent.get_standard_service_name(service_name)
                        )
                        bind_mount_info = BindMountInfo(
                            bind_mount_source, standard_service_name
                        )
                        modified_bind_mounts.append(bind_mount_info)

            new_content = base_content

            for bind_mount_info in modified_bind_mounts:
                bind_mount_file = Path(bind_mount_info.bind_mount).name
                new_bind_mount_root = Path(new_bind_mount_root)

                new_bind_mount = (
                    new_bind_mount_root
                    / bind_mount_info.standard_service_name
                    / bind_mount_file
                )
                new_content = new_content.replace(
                    bind_mount_info.bind_mount, str(new_bind_mount)
                )

            if new_content != base_content:
                compose_file.write_text(new_content)

                # Update cached nodes after the file change
                file_definition = self.yaml_parser.get_compose_file_definition(
                    compose_file, get_extensions=False, is_machine_file=True
                )
                for component in file_definition.nodes.values():
                    self.manager.update_node(
                        component.service_name, component.group_name
                    )

    @staticmethod
    def adds_machine_serial_to_config(machine_info: MachineVersionInfo) -> None:
        """
        Adds the machine serial to the current machine's configuration file. This is
        important for delineating the difference between the shared $MACHINE variable
        and the individual machine serial which is unique to each machine.
        """
        config_path = machine_info.machine_config_path
        settings = dotenv_values(config_path)

        if "MACHINE_SERIAL" not in settings.keys():
            with open(config_path, "a") as f:
                f.write(f"\nMACHINE_SERIAL={machine_info.machine_name}")

    def migrate_base_machine_files(
        self,
        base_machine_compose_files: list[Path],
        destination_folder: Path,
        relative_path_source_location: Path | None = None,
    ) -> None:
        """
        Writes new base machine compose files to the new location given, and updates
        the relative paths to reflect the new location.
        :param base_machine_compose_files: The base machine compose files to copy.
        :param destination_folder: The destination path to the folder to hold the base
         machine compose files for the migration.
        :param relative_path_source_location: The path to use as the location for the
         relative paths in the compose file. Points at the destination path if not
         given. This is helpful when using a specified path to put local changes from
         the migrator.
         For Example:
            The destination path is:
                /tmp_folder
            But we want the relative paths in the compose file to start from:
                /settings/tmp_folder

            So we would use the relative path source location to start the relative at:
                /settings/tmp_folder


        """
        if relative_path_source_location is None:
            relative_path_source_location = destination_folder

        for compose_file in base_machine_compose_files:
            destination_folder.mkdir(parents=True, exist_ok=True)

            destination_path = destination_folder / compose_file.name
            final_compose_location = relative_path_source_location / compose_file.name

            machine_definition = self.yaml_parser.get_compose_file_definition(
                compose_file, get_extensions=False, is_machine_file=True
            )
            updated_raw_config = self.manager.get_full_machine_definition(
                machine_definition,
                simulated_file_location=final_compose_location,
            )

            self.yaml_parser.yaml_reader.dump(
                updated_raw_config, destination_path, default_flow_style=False
            )
            logger.info(
                f"Migrated base machine file: {compose_file} -> {destination_path}"
            )

            self.files_to_remove.add(compose_file)

    def _update_machine_compose_relative_paths(
        self, compose_path: Path, new_location: Path
    ) -> MachineInfo:
        """
        Updates the relative paths in the compose file to be relative to the new
        location.
        :param compose_path: The compose file to update the relative paths for.
        :param new_location: The new location to make the paths relative to.
        :return: A set of modified paths.
        """
        machine_definition = self.yaml_parser.get_compose_file_definition(
            compose_path, get_extensions=False, is_machine_file=True
        )

        for service_name, service_definition in machine_definition.nodes.items():
            extension = service_definition.extends
            if extension:
                extension_path = Path(extension["file"])
                absolute_path = self.yaml_parser.evaluate_relative_path_as_absolute(
                    compose_path, extension_path
                )

                relative_path = os.path.relpath(absolute_path, new_location.parent)
                extension["file"] = relative_path

        return machine_definition

    def migrate_machine_compose_file(
        self,
        compose_file_path: Path,
        destination_path: Path,
        relative_path_source_location: Path | None = None,
    ) -> None:
        """
        Migrates the given compose file to the destination path specified.
        :param compose_file_path: The path to the compose file to migrate.
            E.G: /machines/compose.mx-4127.yml
        :param destination_path: The path to location to migrate the compose file to.
            E.G: /settings/$MACHINE_SERIAL/compose.yml
        :param relative_path_source_location: The path to use as the location for the
         relative paths in the compose file. Points at the destination path if not
         given. This is helpful when using a specified path to put local changes from
         the migrator.
        """
        if relative_path_source_location is None:
            relative_path_source_location = destination_path

        destination_path.parent.mkdir(parents=True, exist_ok=True)

        if not compose_file_path.exists():
            logger.error(
                f"Machine folder does not exist for {self.current_machine_name}: "
                f"{compose_file_path}"
            )
            return

        machine_definition = self.yaml_parser.get_compose_file_definition(
            compose_file_path, get_extensions=False, is_machine_file=True
        )
        updated_raw_config = self.manager.get_full_machine_definition(
            machine_definition, simulated_file_location=relative_path_source_location
        )

        self.yaml_parser.yaml_reader.dump(
            updated_raw_config, destination_path, default_flow_style=False
        )
        logger.info(
            f"Migrated {self.current_machine_name}: {compose_file_path} -> "
            f"{destination_path}"
        )
        self.files_to_remove.add(compose_file_path)

    def migrate_machine_save_files(
        self, save_folder_path: Path, destination_path: Path
    ) -> None:
        """
        Migrates the save folder to the given location.
        :param save_folder_path: The current path to the save folder to migrate.
        :param destination_path: The path to migrate the save folder to.
        """

        logger.info(f"Checking '{self.current_machine_name}' for auto-saves")
        if save_folder_path.exists():
            destination_path.parent.mkdir(parents=True, exist_ok=True)

            shutil.copytree(save_folder_path, destination_path)
            logger.info(
                f"Migrated autosave folder: {save_folder_path} -> {destination_path}"
            )
            self.files_to_remove.add(save_folder_path)

    def migrate_machine_config_files(
        self, source_config_path: Path, destination_path: Path
    ) -> None:
        """
        Migrates the given configuration file to the new location given.
        :param source_config_path: The current path to the configuration file to
         migrate.
        :param destination_path: The path to migrate the configuration file to.
        """
        if source_config_path.exists():
            logger.info(
                f"Migrating config file for {self.current_machine_name}: "
                f"{source_config_path} -> {destination_path}"
            )

            destination_path.parent.mkdir(parents=True, exist_ok=True)

            shutil.copy(source_config_path, destination_path)
            self.files_to_remove.add(source_config_path)

            self.current_machine_config = destination_path

    def migrate_machine_service_files(
        self, service_file_path: Path, destination_path: Path
    ) -> None:
        """
        Migrates the machine service files to the new location.
        :param service_file_path: The current path to the service file to migrate.
        :param destination_path: The path to migrate the service file to.
        """
        if service_file_path.exists():
            logger.info(
                f"Migrating service file for {self.current_machine_name}: "
                f"{service_file_path} -> {destination_path}"
            )

            destination_path.parent.mkdir(parents=True, exist_ok=True)

            shutil.copy(service_file_path, destination_path)
            self.files_to_remove.add(service_file_path)
        else:
            logger.error(f"Service file does not exist for {self.current_machine_name}")

    def migrate_common_settings_file(
        self, source_path: Path, destination_path: Path
    ) -> None:
        """
        Migrates the given path to the common settings file to the new location given.
        :param source_path: The current path to the common settings file to migrate.
        :param destination_path: The path to migrate the common settings file to.
        """
        if source_path.exists():
            logger.info(
                f"Migrating common settings file: {source_path} -> {destination_path}"
            )

            destination_path.parent.mkdir(parents=True, exist_ok=True)

            shutil.copy(source_path, destination_path)
            self.files_to_remove.add(source_path)

    def copy_hdf5_files(
        self,
        component_info: DockerServiceInfo,
        machine_variation: str,
        root_folder: Path,
        destination_root: Path,
    ) -> None:
        for file in component_info.file_names:
            hdf5_rglob = (
                f"{component_info.service_name}/**/{machine_variation}/**/{file}"
            )

            found_files = list(root_folder.rglob(hdf5_rglob))
            if found_files:
                parent_folder = (
                    destination_root / component_info.service_name / machine_variation
                )

                logger.info(f"Migrating hdf5 file: {file} -> {destination_root}")
                self.copy_files_with_common_file_structure(found_files, parent_folder)

    def migrate_hdf5_files(
        self,
        machine_compose_file: Path,
        root_folder: Path,
        destination_root: Path,
        hdf5_dictionary: dict[str, DockerServiceInfo],
    ) -> None:
        """
        Migrates the hdf5 files to the new location.
        :param machine_compose_file: The current path to the machine compose file to
         migrate.
        :param root_folder: The root folder to look for the hdf5 files in.
        :param destination_root: The root path to migrate the hdf5 files to.
        :param hdf5_dictionary: A dictionary of containing info on the components that
         have hdf5 files.
        """
        machine_definition = self.yaml_parser.get_compose_file_definition(
            machine_compose_file, is_machine_file=True
        )

        for service_name in machine_definition.nodes.keys():
            if service_name not in hdf5_dictionary.keys():
                continue

            component_info = hdf5_dictionary[service_name]

            machine_variation = self.config_io.get_evaluated_key_from_machine(
                self.current_machine_name,
                component_info.variation_key,
                "",
                self.current_version_constants,
            )

            if not machine_variation:
                logger.warning(
                    f"Machine variation '{component_info.variation_key}' not "
                    f"associated with any value for {self.current_machine_name} "
                    f"({service_name})."
                )
                continue

            self.copy_hdf5_files(
                component_info,
                machine_variation,
                root_folder,
                destination_root,
            )

    def migrate_defect_files(
        self,
        machine_compose_file: Path,
        root_folder: Path,
        destination_root: Path,
        defect_dictionary: dict[str, DockerServiceInfo],
    ) -> None:
        """
        Migrates the defect files of the current machine to the new location.
        :param machine_compose_file: The current path of the machine compose file.
        :param root_folder: The root folder to look for the defect files in.
        :param destination_root: The root path to migrate the defect files to.
        :param defect_dictionary: A dictionary of containing info on the services that
         have defect files.
        """
        machine_definition = self.yaml_parser.yaml_reader.load(machine_compose_file)

        for service_name, _ in self.yaml_parser.iter_services(machine_definition):
            if service_name in defect_dictionary.keys():
                service_info = defect_dictionary[service_name]

                detector_serial = self.config_io.get_evaluated_key_from_machine(
                    self.current_machine_name,
                    service_info.variation_key,
                    "",
                    self.current_version_constants,
                )
                if not detector_serial:
                    logger.warning(
                        f"Detector serial '{service_info.variation_key}' not "
                        f"found for {self.current_machine_name} ({service_name})."
                    )
                    continue

                found_folders = [
                    file
                    for file in root_folder.rglob(
                        f"{service_info.service_name}/**/{detector_serial}"
                    )
                    if file.is_dir()
                ]
                assert len(found_folders) <= 1

                if not found_folders:
                    logger.warning(
                        f"Could not find defect file for {self.current_machine_name} "
                        f"({service_name})."
                    )
                    continue

                found_folder = found_folders[0]

                dst_path = (
                    destination_root / service_info.service_name / detector_serial
                )
                if not dst_path.exists():
                    self.copy_file(found_folder, dst_path)
                    logger.info(f"Migrated defect file: {found_folder} -> {dst_path}")
                else:
                    logger.info(f"Defect file already migrated: {found_folder}")

    def find_service_name_in_path(
        self, file_path: Path, is_reversed: bool = False
    ) -> str | None:
        """
        Gets the component that shows up first/last in the path given.
        :param file_path: The file path to check for service names.
        :param is_reversed: A flag determining whether path parts should be checked in
         reverse or not.
        :return: The component name or None if no component name was found in the text.
        """
        component_names = self.manager.dependency_graph.get_component_names()

        path_parts = file_path.parts
        if is_reversed:
            path_parts = reversed(path_parts)

        for part in path_parts:
            for component in component_names:
                if component in part:
                    return part

        return None

    def update_build_contexts(
        self, new_path: str, root_path: Path, machines: list[str] | None = None
    ) -> None:
        """
        Updates any occurrence of an invalid build context with the new path given.
        :param new_path: The new path to replace the old path with. The new path must
         be a folder containing the component's items to build.
         I.E:
           /components/
         Where it holds:
           /components/pxm1/<build_files>
        :param root_path: The root path of the compose files to update.
        :param machines: A list of machines to update if their bind mounts are invalid.
        """
        if machines is None:
            machines = self.config_io.get_existing_machines()

        component_compose_files = root_path.rglob("*.yml")

        machine_environments = {}
        for machine in machines:
            machine_environments[machine] = self.config_io.get_machine_environment(
                machine
            )

        for compose_file in component_compose_files:
            invalid_contexts = []
            machine_definition = self.yaml_parser.get_compose_file_definition(
                compose_file, get_extensions=False, is_machine_file=True
            )
            for service_definition in machine_definition.nodes.values():
                build_context = service_definition.context
                if build_context:
                    valid_build_context = False
                    for machine in machines:
                        environment = machine_environments[machine]

                        evaluated_context = Path(
                            self.config_io.evaluate_variables(
                                build_context, environment
                            )
                        )
                        if evaluated_context.exists():
                            valid_build_context = True
                            break

                    if not valid_build_context:
                        invalid_contexts.append(build_context)

            for invalid_context in invalid_contexts:
                component_name = self.find_service_name_in_path(
                    Path(invalid_context), is_reversed=True
                )
                if component_name:
                    final_replacement_path = Path(new_path) / component_name
                    self.replace_text_in_files(
                        invalid_context, str(final_replacement_path), root_path
                    )
                else:
                    logger.error(
                        "Invalid build context with no component name in "
                        f"{compose_file}: {invalid_context}"
                    )

    @staticmethod
    def replace_text_in_files(
        old_path: str,
        replacement_text: str,
        root_folder: Path,
        file_extension: str = ".yml",
    ) -> None:
        """
        Replaces all uses of the path in all files found with the given extension inside
        the root folder.
        :param old_path: The text of the old path that is general enough to handle
        :param replacement_text: The text to replace the old path/text with.
        variations but enough to replace unique instances of the path.
            E.G.
                Using the old path: selected_settings/selected_machine.config
                Replaces both:
                    $CIDER_REPO/selected_settings/selected_machine.config
                    ../../selected_settings/selected_machine.config
        :param root_folder: The folder to look for the files with the matching file
         extension in.
        :param file_extension: File extension to look for.
            Given in the format:
                .yml
                .txt
                etc.
        """
        for compose_file in root_folder.rglob(f"*{file_extension}"):
            compose_content = compose_file.read_text()
            old_path_regex = re.compile(r"[\w$/.]*" + re.escape(old_path))

            new_content = re.sub(old_path_regex, replacement_text, compose_content)

            if new_content != compose_content:
                compose_file.write_text(new_content)
                logger.info(f"Updated {compose_file} with new path: {replacement_text}")

    def copy_file(
        self, source_path: Path, dst_path: Path, remove_files: bool = True
    ) -> None:
        """
        Copies the file from the source path to the destination path.
        :param source_path: The path to the source file to copy.
        :param dst_path: The destination path to copy to.
        :param remove_files: If True, the source file will be added to the files to
            remove set to be removed later. If False, the file will not be
            removed from the source location.
        """
        if source_path.exists():
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            if source_path.is_dir():
                if dst_path.exists():
                    shutil.rmtree(dst_path)
                shutil.copytree(source_path, dst_path)
            else:
                shutil.copy(source_path, dst_path)

            if remove_files:
                self.files_to_remove.add(source_path)
        else:
            logger.warning(f"Source file '{source_path}' does not exist.")

    def copy_files_with_common_file_structure(
        self, files: list[Path], destination_root: Path
    ) -> None:
        """
        Copies the files to the destination root, preserving the common file structure
        of the files.
        :param files: The files to copy.
        :param destination_root: The destination root to copy the files to.
        :return: The common file structure of the files.
        """
        if len(files) > 1:
            common_relative = os.path.commonpath(files)
        else:
            common_relative = None

        for found_file in files:
            common_file_structure = found_file.name
            if common_relative:
                common_file_structure = found_file.relative_to(common_relative)

            dst_path = destination_root / common_file_structure

            self.copy_file(found_file, dst_path)


@dataclass
class BindMountInfo:
    bind_mount: str
    standard_service_name: str


def main():
    set_up_logger("machine_file_migrator")
    config_io = ConfigIO()
    script_adapter = ScriptAdapter(config_io)
    operate_machine = OperateMachine(script_adapter)
    machine_selector = MachineSelector(operate_machine)
    config_manager = MachineCreator(machine_selector)

    manager = DockerComposeFileManager(config_manager)
    current_machine = MachineVersionInfo.create_null_machine()
    machine_migrator = MachineFileMigrator(manager, current_machine)
    logger.info(machine_migrator.current_machine_name)


if __name__ == "__main__":
    main()
