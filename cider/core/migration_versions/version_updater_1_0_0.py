import logging
import re
import shutil
from pathlib import Path

from cider.core.constants import ComponentType
from cider.core.defect_correction import DefectCorrector
from cider.core.machine_file_migrator import MachineFileMigrator
from cider.core.medm_io import MedmIO
from cider.core.migration_versions.base_updater import AbstractVersionUpdater
from cider.core.utils.utils import find_text
from cider.core.version_constants.version_constants_1_0_0 import VersionConstants_1_0_0
from cider.core.version_constants.version_constants_1_1_2 import VersionConstants_1_1_2
from cider.core.version_handler import MachineVersionInfo

logger = logging.getLogger(__name__)


class VersionUpdater_1_0_0(AbstractVersionUpdater):
    FLY_SCAN_SUPPORT_COMMAND = "< fly_scan.cmd"
    SPII_COMMAND = "< SPiiPlus.cmd"
    DAILY_AUTO_SAVE_COMMAND = "save_restoreSet_periodicDatedBackups(1440)"
    MICROSTEPPING_COMMAND_ARG = "SEND_STR_CMD"
    SLEEP_COMMAND = "epicsThreadSleep 1\n"
    QD_CALIBRATE_VARIATIONS = {"config.cmd", "config.json"}
    SIGRAY_BASE_GROUP_NAME = "sigray_base"
    QD_ATTRIBUTE_PV = "XSPRESS3-EXAMPLE:HDF1:XMLFileName"
    AREA_DETECTOR_VERSION = "R3-14"
    _DEFAULT_QD_XML_PATH = (
        "/opt/epics/synApps/support/areaDetector-R3-14/"
        "xspress3/hdfdefs/sigray_hdf5_layout.xml"
    )
    XIMEA_XML_PVS = [
        "RD0001:cam1:NDAttributesFile",
        "RD0001:HDF1:XMLFileName",
    ]
    _DEFAULT_XIMEA_XML_PATH = "/opt/epics/ximea"
    Z_DETECTOR_COMMAND = 'iocshLoad("zDetector.iocsh")'
    FILTER_WHEEL_COMMAND_PREFIX = 'iocshLoad("filter_wheel.iocsh"'
    NEW_PXM1_PREFIX_LINE = 'epicsEnvSet("P", "$(GALIL_PREFIX)")'
    NEW_MCDAQ_PREFIX_LINE = "P=${HOSTSHORT}E1608:"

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
    def current_version(self) -> VersionConstants_1_0_0:
        return VersionConstants_1_0_0(self.root_path)

    @property
    def next_version(self) -> VersionConstants_1_0_0:
        return VersionConstants_1_1_2(self.root_path)

    def update(self, skip_base_files: bool = False) -> None:
        pass

    def update_component_compose_files(self) -> None:
        pass

    # ------- Post update functions -------

    def convert_from_single_tucsen_port_to_multi_tucsen_port(self) -> None:
        """
        Renames all instances of:
            - TUCSEN1_PORT to TUCSEN1_PORT
            - TUCSEN1_TL_PORT to TUCSEN1_TL_PORT

        This became required when we added the ability to run multiple tucsen IOCs
        from the tucsen docker.
        """
        logger.info("Renaming TUCSEN port variables to TUCSEN1")

        all_files = self.config_io.get_existing_config_files()
        extensions = ["*.yml", "*.sh", "test/test_files/**/*.bats"]
        for extension in extensions:
            all_files.extend(list(self.latest_constants._cider_root.rglob(extension)))

        values_to_replace = [
            ("TUCSEN_PORT", "TUCSEN1_PORT"),
            ("TUCSEN_TL_PORT", "TUCSEN1_TL_PORT"),
        ]
        for file in all_files:
            if file.is_file():
                with open(file, "rb+") as f:
                    lines = f.readlines()
                    f.seek(0)
                    for line_no, line in enumerate(lines, 1):
                        for old_value, new_value in values_to_replace:
                            old_value_encoded = old_value.encode()
                            if old_value_encoded in line:
                                new_value_encoded = new_value.encode()
                                line = line.replace(
                                    old_value_encoded, new_value_encoded
                                )
                                logger.info(
                                    f"Renamed {old_value} to {new_value} in {file.name}"
                                    f" on line {line_no}"
                                )
                        f.write(line)
                    f.truncate()

    def allow_dynamic_filter_wheel_pv(self) -> None:
        """
        Modifies the filter wheel so that you can pass in a PV instead of defaulting
        to DMC01:C by using iocshLoad with the FILT_MTR variable.
        """
        # Find all st.cmd files that have "< filter_wheel.iocsh"
        st_cmd_pattern = "pxm1/**/st.cmd"
        pxm1_start_files = list(
            self.latest_constants.MACHINE_SETTINGS_FOLDER.rglob(st_cmd_pattern)
        )
        component_start_files = list(
            self.latest_constants.COMPONENTS_FOLDER.glob(st_cmd_pattern)
        )

        pxm1_start_files.extend(component_start_files)

        old_value = "< filter_wheel.iocsh"
        new_value = 'iocshLoad("filter_wheel.iocsh", "FILT_MTR=$(GALIL_PREFIX)DMC01:C")'
        line_to_remove = 'epicsEnvSet("FILT_MTR", "$(GALIL_PREFIX)DMC01:C")'

        for file in pxm1_start_files:
            with open(file, "r+") as f:
                # Get contents and move cursor back to the top
                lines = f.readlines()
                f.seek(0)

                for line in lines:
                    # Skip lines we want to remove
                    if line_to_remove not in line:
                        # Update the filter_wheel call
                        line = line.replace(old_value, new_value)
                        f.write(line)

                # Remove extra lines from the original contents (if lines are removed)
                f.truncate()

    def rename_meer_ioc(self) -> None:
        """
        Renames the folder in IOC_DATA 'ioc-GROUP_NAME-meer-tcp' to 'meer'. To avoid
        issues with its autosave folders being named differently from its standard
        container name.
        """
        for folder in self.latest_constants.IOC_DATA.glob("ioc-*-meer-tcp"):
            new_folder = folder.parent / "meer"
            if new_folder.exists():
                logger.warning(
                    f"Meer folder already exists in {folder.parent}, skipping rename."
                )
                continue

            folder.rename(new_folder)

    def replace_pxm1_docker_in_machines_with_sigray_base_version(self) -> None:
        """
        Migrates any machine compose file in the machines folder that uses
        pxm1-gen2-iocs to use the service that was migrated into sigray-base. This is
        done by removing the component using the :class:`DockerComposeFileManager`.
        """
        yml_components = self.manager.machine.nodes

        for yml_component in yml_components:
            if yml_component.service_name == "pxm1-gen2-iocs":
                self.manager.remove_component(
                    yml_component.service_name,
                    is_unique_service_name=True,
                    remove_environment_variables=False,
                    group_name="pxm1",
                )
                self.manager.remove_component(
                    "pxm1-base",
                    is_unique_service_name=True,
                    remove_environment_variables=False,
                    group_name="pxm1",
                )
                self.manager.add_component(
                    "pxm1", self.SIGRAY_BASE_GROUP_NAME, add_environment_variables=False
                )

    def replace_manta_docker_in_machines_with_sigray_base_version(self) -> None:
        yml_components = self.manager.machine.nodes

        for yml_component in yml_components:
            if yml_component.group_name == "manta":
                if (
                    yml_component.service_name == "manta-align"
                    or yml_component.service_name == "manta-safety"
                ):
                    logger.info(
                        f"Removing {yml_component.service_name} from "
                        f"{self.machine_name}"
                    )
                    self.manager.remove_component(
                        yml_component.service_name,
                        is_unique_service_name=True,
                        remove_environment_variables=False,
                        group_name="manta",
                    )
                    self.manager.add_component(
                        yml_component.service_name,
                        self.SIGRAY_BASE_GROUP_NAME,
                        add_environment_variables=False,
                    )
        # Make sure that the manta-base component is removed from the machine as
        # there could be no dependencies that use it, but it's still in the file.
        self.manager.remove_component(
            "manta-base",
            is_unique_service_name=True,
            remove_environment_variables=False,
            group_name="manta",
        )

    def replace_meer_docker_in_machines_with_sigray_base_version(self) -> None:
        yml_components = self.manager.machine.nodes

        for yml_component in yml_components:
            if yml_component.group_name == "meer":
                logger.info(f"Upgrading meer in {self.machine_name}")

                self.manager.remove_component(
                    yml_component.service_name,
                    is_unique_service_name=True,
                    remove_environment_variables=False,
                )
                self.manager.add_component(
                    yml_component.service_name,
                    self.SIGRAY_BASE_GROUP_NAME,
                    add_environment_variables=False,
                )

    def convert_json_defect_files_to_pixel_maps(self) -> None:
        """
        Find all detectors that have json defect files and convert them to Pixel Map
        files to save space in the repository (KB vs MB).
        """
        corrector = DefectCorrector(self.latest_constants)

        for component in ComponentType:
            for detector in corrector.get_detectors(component):
                if not detector.pixel_map_file.exists():
                    logger.info(
                        f"Converting json to pixel map for {component.value} with "
                        f"id {detector.serial_number}"
                    )
                    detector.convert_json_to_pixel_map()

    def add_fly_scan_support(self) -> None:
        """
        Adds fly scan to the specified machine. Note that only machines that meet
        these requirements will have it added:

        - Machine uses the apx1 or pxm1 component
        - Machine's motion startup file has a PI controller option
        - Machine's motion startup file does not already have fly scan support
        """
        files = self.manager.get_motion_docker_startup_files(
            self.manager.COMPONENTS_WITH_FLY_SCAN_SUPPORT
        )
        for file in files:
            self._add_fly_scan_command_to_file(file)

    def _add_fly_scan_command_to_file(self, file: Path) -> None:
        """
        Adds the fly scan command to the motion startup file.
        :param file: Motion startup file to add the command to.
        :return: True if the command was added. False otherwise.
        """
        lines_to_add = [
            "\n",
            "# Fly scan support\n",
            self.FLY_SCAN_SUPPORT_COMMAND + "\n",
        ]

        # If it does not have fly_scan.cmd, add it
        with open(file, "r") as f:
            lines = f.readlines()

        searched_line_nums = find_text(self.SPII_COMMAND, lines, reverse_indexes=True)
        found_fly_scan_command = find_text(
            self.FLY_SCAN_SUPPORT_COMMAND, lines, reverse_indexes=True
        )

        if not found_fly_scan_command:
            # Check for irregular files that we may have missed
            if not searched_line_nums:
                assert (
                    False
                ), f"{file} is missing the required PI controller to run fly scan."

            # Add the fly scan command to the file
            for found_line in searched_line_nums:
                lines[found_line:found_line] = lines_to_add

            with open(file, "w") as f:
                f.writelines(lines)

            logger.info(f"Added fly scan support to {self.machine_name}")

    def add_daily_auto_saves_to_motion_dockers(self) -> None:
        """
        Adds a command to the motion docker startup files to enable daily auto-saves.
        """
        lines_to_add = [
            "\n",
            "# Daily auto-saves\n",
            f"{self.DAILY_AUTO_SAVE_COMMAND}\n\n",
        ]

        files = self.manager.get_motion_docker_startup_files()
        for file in files:
            content = file.read_text()

            found_command = find_text(self.DAILY_AUTO_SAVE_COMMAND, content)
            if found_command:
                continue

            with open(file, "a") as f:
                f.writelines(lines_to_add)

            logger.info(
                f"Updated '{self.machine_name}' motion docker file with daily "
                f"auto-saves. ({file})"
            )

    @staticmethod
    def add_command_after_index(
        lines: list[str],
        line_index: int,
        commands: list[str],
    ) -> bool:
        """
        Modifies the given lines by adding a command at the specified line indexes.
        :param lines: The lines to modify.
        :param line_index: The line index to add the command after.
        :param commands: The command to add to the lines.
        :return: True if the file was modified, False otherwise.
        """
        insert_line_number = line_index + 1
        command_added = False
        for command in commands:
            # Check if the command already exists at the next line
            if insert_line_number < len(lines) and command in lines[insert_line_number]:
                continue

            # If inserting at the end, ensure newlines
            command_to_write = command
            if len(lines) == insert_line_number - 1:
                command_to_write = "\n" + command_to_write + "\n\n"
            lines.insert(insert_line_number, command_to_write)

            command_added = True
            insert_line_number += 1

        return command_added

    def add_sleep_after_microstepping_calls(self) -> None:
        """
        Adds a sleep command after calls that use the microstepping command
        argument.

        This is to ensure that the all the microstepping values are properly set and a
        sleep command seems to make this work consistently
        """
        motion_files = self.manager.get_motion_docker_startup_files()

        for file in motion_files:
            with open(file, "r") as f:
                lines = f.readlines()

            found_lines_indexes = find_text(
                self.MICROSTEPPING_COMMAND_ARG,
                lines,
                match_all_occurrences=True,
                reverse_indexes=True,
            )

            write_file = False
            for index in found_lines_indexes:
                # If the line is already commented, skip it
                command_to_write = self.SLEEP_COMMAND
                if lines[index].startswith("#"):
                    command_to_write = "# " + command_to_write

                index_modified = self.add_command_after_index(
                    lines, index, [command_to_write]
                )
                if index_modified:
                    write_file = True

            if not write_file:
                continue

            with open(file, "w") as f:
                f.writelines(lines)

            logger.info(f"Added sleep command after microstepping calls in {file.name}")

    def add_qd_calibrate_component_variations(self) -> None:
        """
        Adds the configuration files for the QD Calibrate component to the machine
        components folder. This is done to ensure that QD calibrate settings get
        properly stored with the machine rather than in the common settings folder.
        """
        if ComponentType.QD_CALIBRATE.value not in self.manager.machine.component_dict:
            logger.info(
                "QD Calibrate component not found in the machine. "
                "Skipping adding variations."
            )
            return

        common_folder = (
            self.latest_constants.COMPONENTS_FOLDER / "qd_calibrate" / "common"
        )

        for filename in self.QD_CALIBRATE_VARIATIONS:
            config_file = common_folder / filename
            assert config_file.exists()

            # Copy the file to the new location
            component_folder = self.latest_constants.get_machine_components_folder(
                self.machine_name
            )
            destination_path = component_folder / "qd_calibrate" / filename
            if destination_path.exists():
                logger.info(
                    f"QD Calibrate variation file already exists at "
                    f"'{destination_path}', skipping copy."
                )
                continue

            self.machine_file_migrator.copy_file(
                config_file, destination_path, remove_files=False
            )

            logger.info(
                f"Created QD variation file from '{config_file}' -> "
                f"'{destination_path}'"
            )

    def replace_apx1_with_sigray_base_version(self) -> None:
        """
        Updates the APX1 component to use the sigray_base image instead of the old
        pxm1-gen2-iocs image.
        """
        components = list(self.manager.machine.component_dict.values())
        for component in components:
            if component.group_name == "apx1":
                logger.info(
                    f"Swapping {component.name} ({component.group_name}) from "
                    f"{self.machine_name} to {self.SIGRAY_BASE_GROUP_NAME}"
                )
                self.manager.remove_component(
                    component.name, remove_environment_variables=False
                )

                self.manager.add_component(
                    "apx1",
                    group_name=self.SIGRAY_BASE_GROUP_NAME,
                    add_environment_variables=False,
                )

    def replace_andor_with_sigray_base_version(self) -> None:
        """
        Updates the Andor component to use the sigray_base image instead of the old
        andor image.
        """
        components = list(self.manager.machine.component_dict.values())
        for component in components:
            if component.group_name == "andor" and component.name != "andor-base":
                logger.info(
                    f"Swapping {component.name} ({component.group_name}) from "
                    f"{self.machine_name} to {self.SIGRAY_BASE_GROUP_NAME}"
                )
                self.manager.remove_component(
                    component.name,
                    is_unique_service_name=True,
                    remove_environment_variables=False,
                )
                self.manager.add_component(
                    component.name,
                    group_name=self.SIGRAY_BASE_GROUP_NAME,
                    add_environment_variables=False,
                )

    def update_qd_auto_save_xml_path(self, update_current_saves: bool = False) -> None:
        """
        Updates the path to the attributes file for hdf5 files to use the new
        areaDetector version, if it's already part of the current path.
        :param update_current_saves: If True, updates the ioc that is currently running.
            If False, updates the machine's settings.
        """
        affected_save_file = "auto_settings.sav"

        if update_current_saves:
            self.save_load_manager.source_dir = (
                self.save_load_manager.CURRENTLY_USED_SETTINGS
            )
        else:
            self.save_load_manager.source_dir = self.machine_name

        pv_value = self.machine_file_migrator.save_load_manager.read_autosave_pv(
            ComponentType.QD, affected_save_file, self.QD_ATTRIBUTE_PV
        )
        if not pv_value:
            logger.error(f"No PVs found for QD under the key {self.QD_ATTRIBUTE_PV}")
            return

        if pv_value == "0":
            # If the array is empty, then set the value to the default
            updated_value = self._DEFAULT_QD_XML_PATH
        else:
            updated_value = re.sub(
                r"areaDetector-[^/]*",
                f"areaDetector-{self.AREA_DETECTOR_VERSION}",
                pv_value,
            )

        self.machine_file_migrator.save_load_manager.set_autosave_pv(
            ComponentType.QD,
            affected_save_file,
            self.QD_ATTRIBUTE_PV,
            updated_value,
            convert_value_to_array=True,
        )
        logger.info(
            f"Updated QD autosave XMLFileName PV from '{pv_value}' to '{updated_value}'"
        )

    def update_ximea_autosave_xml_path(
        self, update_current_saves: bool = False
    ) -> None:
        """
        Updates affected Ximea PVs to use the new bind mount path for Ximea attribute
        and structure files.
        :param update_current_saves: If True, updates the saves in iocData. If False,
            updates the machine's saves.
        """
        affected_save_file = "auto_settings.sav"

        machine_environment = self.config_io.get_machine_environment(self.machine_name)

        if update_current_saves:
            self.save_load_manager.source_dir = (
                self.save_load_manager.CURRENTLY_USED_SETTINGS
            )
        else:
            self.save_load_manager.source_dir = self.machine_name

        for affected_pv in self.XIMEA_XML_PVS:
            pv_value = self.save_load_manager.read_autosave_pv(
                ComponentType.XIMEA, affected_save_file, affected_pv
            )
            repo_root = self.config_io.evaluate_variables(
                f"${self.constants.CIDER_REPO_ENV_VAR}", machine_environment
            )

            if not pv_value or repo_root not in pv_value:
                continue

            updated_value = pv_value.replace(repo_root, "/opt/epics")
            self.save_load_manager.set_autosave_pv(
                ComponentType.XIMEA,
                affected_save_file,
                affected_pv,
                updated_value,
                convert_value_to_array=True,
            )
            logger.info(
                f"Updated ximea '{affected_pv}' from '{pv_value}' -> "
                f"'{updated_value}'"
            )

    def add_z_detector_to_motion_files(self) -> None:
        """
        Adds the z detector command to the motion docker startup files for pxm1
        """
        lines_to_add = [
            "\n",
            "\n# Virtual Z motor support\n",
            f"# {self.Z_DETECTOR_COMMAND}\n",
        ]

        files = self.manager.get_motion_docker_startup_files([ComponentType.PXM1])
        for file in files:
            with open(file, "r") as f:
                content = f.readlines()

            found_command = find_text(self.Z_DETECTOR_COMMAND, content)
            if found_command:
                continue

            indexes = find_text(
                self.FILTER_WHEEL_COMMAND_PREFIX,
                content,
                match_all_occurrences=True,
            )
            if not indexes:
                logger.error(
                    "Could not find filter wheel command in motion file after to add z "
                    "detector command after."
                )
                continue

            index_to_insert_command = indexes[-1]
            commanded_added = self.add_command_after_index(
                content, index_to_insert_command, lines_to_add
            )

            if not commanded_added:
                continue

            with open(file, "w") as f:
                f.writelines(content)

            logger.info(f"Updated {file} with Detector Z motor support")

    def generate_checkpoint_files(self) -> None:
        """
        Generates checkpoint files from the current machine settings for
        automatic checkpoint loading on docker start.
        """
        # Get the save files for the machine
        self.save_load_manager.source_dir = self.machine_name
        self.save_load_manager.machine_to_save_to = (
            self.save_load_manager.CURRENTLY_USED_SETTINGS
        )

        component_files = self.save_load_manager._source_machine.files.items()
        for component, files in component_files:
            for save_file in files:
                current_component_folder = (
                    self.save_load_manager.currently_used_machine.get_component_folder(
                        component
                    )
                )
                if current_component_folder is None:
                    current_component_folder = Path(
                        f"/opt/epics/iocData/{component}/autosave"
                    )

                checkpoint_file = self.save_load_manager.get_save_checkpoint_file_path(
                    current_component_folder / save_file.name
                )
                if not checkpoint_file.exists():
                    checkpoint_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(save_file, checkpoint_file)
                    logger.info(f"Created checkpoint file at '{checkpoint_file}'")

    def fix_pxm1_prefix(self) -> None:
        """
        Fixes bug where PXM1_PREFIX was ignored.
        """
        is_source_system = self.machine_name.startswith("src")
        if not is_source_system:
            return

        startup_files = self.manager.get_motion_docker_startup_files()
        if not startup_files:
            return

        for file in startup_files:
            contents = file.read_text()
            contents = contents.replace(
                'epicsEnvSet("P", "$(GALIL_PREFIX)DMC:")',
                self.NEW_PXM1_PREFIX_LINE,
            )
            file.write_text(contents)

    def update_medm_prefix_for_mcdaq_e1608(self) -> None:
        """
        Updates the prefix for the mcdaq E1608 in the start_medm_screens.sh file.
        It was changed from P=${HOSTSHORT}E1608:1: ->  "P=${HOSTSHORT}E1608:
        """
        medm = self.manager.machine.get_component("medm")
        if not medm:
            return

        folder = medm.get_variation_folder()
        medm_io = MedmIO()
        loaded = medm_io.load(folder)
        if not loaded:
            return

        contents = medm_io.start_script.read_text()
        contents = contents.replace(
            "P=${HOSTSHORT}E1608:1:",
            self.NEW_MCDAQ_PREFIX_LINE,
        )
        medm_io.start_script.write_text(contents)

    def post_update(self, is_final_machine: bool) -> None:
        self.replace_pxm1_docker_in_machines_with_sigray_base_version()
        self.replace_manta_docker_in_machines_with_sigray_base_version()
        self.replace_meer_docker_in_machines_with_sigray_base_version()
        self.replace_apx1_with_sigray_base_version()
        self.replace_andor_with_sigray_base_version()

        self.add_fly_scan_support()
        self.add_z_detector_to_motion_files()
        self.add_daily_auto_saves_to_motion_dockers()
        self.add_sleep_after_microstepping_calls()
        self.add_qd_calibrate_component_variations()
        self.update_qd_auto_save_xml_path()
        self.update_ximea_autosave_xml_path()
        self.generate_checkpoint_files()
        self.fix_pxm1_prefix()
        self.update_medm_prefix_for_mcdaq_e1608()

        if is_final_machine:
            self.rename_meer_ioc()

            self.convert_from_single_tucsen_port_to_multi_tucsen_port()
            self.allow_dynamic_filter_wheel_pv()

            self.convert_json_defect_files_to_pixel_maps()
            self.update_qd_auto_save_xml_path(update_current_saves=True)
            self.update_ximea_autosave_xml_path(update_current_saves=True)
