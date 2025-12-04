import os
import shutil
import tempfile
import unittest
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from cider.core.config_io import ConfigIO
from cider.core.constants import (
    BasePathConstants,
    ComponentType,
    DockerServiceInfo,
    PathConstants,
)
from cider.core.defect_correction import DefectCorrector
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.machine_file_migrator import MachineFileMigrator
from cider.core.migration_versions.version_updater_1_0_0 import VersionUpdater_1_0_0
from cider.core.migrator import CiderMigrator
from cider.core.post_updater import PostUpdater
from cider.core.save_load_manager import SaveLoadManager
from cider.core.script_adapter import ScriptAdapter
from cider.core.utils.utils import find_text, recursive_default_dict
from cider.core.version_constants.version_constants_1_0_0 import VersionConstants_1_0_0
from cider.core.version_handler import VersionHandler
from cider.core.yaml_parser import YamlParser
from cider.core.yml_docker_component import YmlDockerComponent


class TestMachinesMigrated(unittest.TestCase):
    """
    Tests the current repository if all the machines are migrated to the latest
    version's directory structure.
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.constants = PathConstants()
        cls.migrator = CiderMigrator()
        cls.post_updater = PostUpdater()
        cls.test_machines = cls.migrator.config_manager.existing_machines

    @property
    def machine_creator(self) -> MachineCreator:
        return self.post_updater.config_manager

    @property
    def manager(self) -> DockerComposeFileManager:
        return self.post_updater.manager

    @property
    def config_io(self) -> ConfigIO:
        return self.post_updater.config_manager.config_io

    @property
    def yaml_parser(self) -> YamlParser:
        return self.post_updater.manager.dependency_graph.yaml_parser

    @property
    def version_handler(self) -> VersionHandler:
        return self.post_updater.version_handler

    @property
    def version_constants(self) -> BasePathConstants:
        return self.post_updater.constants

    @property
    def machine_file_migrator(self) -> MachineFileMigrator:
        return self.migrator.machine_migrator

    @property
    def save_load_manager(self) -> SaveLoadManager:
        return self.machine_file_migrator.save_load_manager

    def test_meer_is_upgraded_to_sigray_base(self) -> None:
        for machine in self.test_machines:
            self.manager.select_machine(machine)
            yml_components = self.manager.machine.nodes

            outdated_machines = set()
            meers = {"meer-usb", "meer-tcp"}
            for component in yml_components:
                if component.service_name in meers:
                    if "sigray_base" != component.group_name:
                        outdated_machines.add(machine)

            assert outdated_machines == set()

    def test_all_defect_files_have_pixel_maps(self) -> None:
        corrector = DefectCorrector(self.constants)

        bad_detectors = set()
        for component in corrector.components_with_defect_files:
            for detector in corrector.get_detectors(component):
                if not detector.pixel_map_file.exists():
                    bad_detectors.add(
                        detector.pixel_map_file.relative_to(self.constants._cider_root)
                    )

        assert bad_detectors == set()

    def test_machines_with_spii_can_run_fly_scan(self) -> None:
        machines_without_fly_scan_support = set()
        fly_scan_requirements = [
            VersionUpdater_1_0_0.FLY_SCAN_SUPPORT_COMMAND,
            VersionUpdater_1_0_0.SPII_COMMAND,
        ]

        for machine in self.test_machines:
            self.manager.select_machine(machine)
            files = self.manager.get_motion_docker_startup_files(
                self.manager.COMPONENTS_WITH_FLY_SCAN_SUPPORT
            )
            for file in files:
                contents = file.read_text()
                can_run_fly_scan = all(
                    command in contents for command in fly_scan_requirements
                )
                if not can_run_fly_scan:
                    machines_without_fly_scan_support.add(machine)

        assert (
            machines_without_fly_scan_support == set()
        ), f"Machines missing fly scan support: {machines_without_fly_scan_support}"

    def test_pxm1_prefix_is_correct_for_source_systems(self) -> None:
        """
        Tests that the PXM1 prefix is correct in the motion startup file.
        This only checks the source systems, because they should have PVs like
            SRC-AM02:DMC01:A
            SRC-AM02:scan1

        However, the rest of the product groups currently do not expect
        the motor PVs and the other PVs to have the same prefix. For example:
            DMC01:A
            pxm1:scan1
        """
        bad_machines = set()

        source_machines = [
            machine for machine in self.test_machines if machine.startswith("src")
        ]
        for machine in source_machines:
            self.manager.select_machine(machine)
            files = self.manager.get_motion_docker_startup_files()

            # Systems like mx-4122 (old) or src-am01 (hybrid CIDER) won't have this
            if not files:
                continue

            for file in files:
                contents = file.read_text()
                if VersionUpdater_1_0_0.NEW_PXM1_PREFIX_LINE not in contents:
                    bad_machines.add(machine)

        assert bad_machines == set()

    def test_mcdaq_prefix_is_correct(self) -> None:
        """
        Tests that the MCDAQ prefix is correct in the motion startup file.
        """
        bad_machines = set()

        for machine in self.test_machines:
            component_names = self.manager.machine.component_names
            if "mcdaq" not in component_names:
                continue

            if not self.manager.machine.has_medm():
                continue

            contents = self.manager.medm_io.start_script.read_text()
            if VersionUpdater_1_0_0.NEW_MCDAQ_PREFIX_LINE not in contents:
                bad_machines.add(machine)

        assert bad_machines == set()

    def test_machine_serial_matches_path(self) -> None:
        """
        Tests that the machine serial number environment variable matches its machine’s
        folder.
        """
        invalid_machines = []

        for machine in self.test_machines:
            machine_path = self.constants.get_config_file_path(machine)
            assert machine_path.exists()

            machine_environment = self.config_io.load_config(machine)
            machine_serial_env = machine_environment.get("MACHINE_SERIAL")
            assert machine_serial_env is not None

            if machine_serial_env != machine_path.parent.stem:
                invalid_machines.append(machine)

        assert invalid_machines == []

    def check_volumes(
        self,
        bind_mounts: list[Path],
        component: YmlDockerComponent,
        machine_name: str,
    ) -> list[Path]:
        """
        Checks the volume for any path that doesn't exist.
        :param bind_mounts: The bind mounts to check.
        :param component: The component to check the volumes for.
        :param machine_name: The name of the machine.
        :return: A list of the bind mounts that are invalid.
        """
        invalid_bind_mounts = []
        for bind_mount in bind_mounts:
            if self.is_edge_case(machine_name, component.service_name, bind_mount):
                continue

            try:
                if not bind_mount.exists():
                    invalid_bind_mounts.append(bind_mount)

            except PermissionError:
                pass

        return invalid_bind_mounts

    @staticmethod
    def is_edge_case(
        machine_name: str | None = None,
        component_name: str | None = None,
        bind_mount: Path | None = None,
    ) -> bool:
        """
        Handles edge cases for the tests that handle migrating machine specific files to
        their own directory.
        An edge case is a machine, bind_mount, or component_name that won't be needed to
        check due to certain
        circumstances.
        Currently, returns True for the following cases:
        - When the machine is controls01.
            - This is because it doesn't have variation files and isn't a priority.
        - When the machine is src-am01, or src-rt03 and is missing its medm
           start_medm_screens.sh script.
            - These are local and won't be moved to the settings folder.
        - When the bind mount is the 'all_adl' folder for the medm component and doesn't
           exist.
            - This is because most use the common folder instead.
        - When the bind mount isn't needed to check exists.
            - Some bind mounts like /data, /media/f, /iocData will fail on the jenkins
              Node so there is no need to
              check them.
        :param machine_name: The machine's serial number in which to check.
        :param component_name: The component's name to check for edge cases or None if
         that isn't needed by the calling function.
        :param bind_mount: The bind mount path to check is an edge case or None if it
         isn't needed by the calling function.
        :return: A boolean that represents whether the given information is an edge case
         or not.
        """
        if machine_name in ["controls01", "migration-machine"]:
            return True

        if component_name and bind_mount:
            bind_mount_edge_cases = [
                "/data",
                "/media/f",
                "aravis/generated_files",
                "/iocData/",
            ]
            if any(edge_case in str(bind_mount) for edge_case in bind_mount_edge_cases):
                return True
            elif component_name == "medm":
                try:
                    if bind_mount.stem == "all_adl" and not bind_mount.exists():
                        return True
                    elif (
                        machine_name in ["src-am01", "src-rt03"]
                        and not bind_mount.exists()
                    ):
                        return True
                except PermissionError:
                    pass

        return False

    def get_expected_defect_hdf5_path(
        self, service: str, machine_variation: str, is_defect_files: bool
    ) -> Path:
        """
        Gets the expected path for the defect files or the hdf5 files, since they share
        the same file stucture.
        :param service: The service to get the path for.
        :param machine_variation: The machine variation to get the path for.
        :param is_defect_files: A flag that indicates whether the path is for defect
         files or not.
        :return: The path to the defect or hdf5 folder.
        """
        version_constants = VersionConstants_1_0_0(self.constants._cider_root)

        if is_defect_files:
            component = ComponentType(service)
            assert component is not None, f"'{service}' is not a valid " "component"
            expected_path = version_constants.get_defect_file_folder(
                component, machine_variation
            )
        else:
            expected_path = version_constants.get_hdf5_file_folder(
                service, machine_variation
            )

        return expected_path

    def check_defect_hdf5_folders(
        self, component_dictionary: dict[str, DockerServiceInfo], is_defect_files: bool
    ) -> None:
        """
        Checks that the defect hdf5 folders are migrated to correctly to the new
        directory by checking if any of the existing machines variation folders
        exist in the new directory.
        """
        invalid_bind_mounts = []
        for machine in self.test_machines:
            machine_compose_file = self.constants.get_machine_compose_file_path(machine)

            machine_definition = self.yaml_parser.get_compose_file_definition(
                machine_compose_file, get_extensions=False, is_machine_file=True
            )

            for component in machine_definition.nodes.keys():
                if component not in component_dictionary.keys():
                    continue

                component_info = component_dictionary[component]

                machine_variation = self.config_io.get_evaluated_key_from_machine(
                    machine, component_info.variation_key, ""
                )

                if not machine_variation:
                    continue

                expected_path = self.get_expected_defect_hdf5_path(
                    component, machine_variation, is_defect_files
                )
                if not expected_path.exists():
                    invalid_bind_mounts.append(expected_path)

        assert invalid_bind_mounts == []

    def test_machine_hdf5_is_migrated(self) -> None:
        """
        Tests that the migrator successfully migrates the hdf5 files to the new
        directory. By checking if any of the existing machines variation folders
        aren't migrated to the new directory.
        """
        version_constants = VersionConstants_1_0_0(self.constants._cider_root)
        self.check_defect_hdf5_folders(version_constants.hdf5_variation_dict, False)

    def test_machine_defect_folders_migrated(self) -> None:
        """
        Tests that the migrator successfully migrates the defect files to the new
        directory. By checking if any of the existing machines variation folders
        aren't migrated to the new directory.
        """
        version_constants = VersionConstants_1_0_0(self.constants._cider_root)
        self.check_defect_hdf5_folders(version_constants.defect_variation_dict, True)

    def test_component_bind_mounts(
        self, machines_to_test: list[str] | None = None
    ) -> None:
        """
        Tests that the migrator successfully migrate the variation folders of a
        component to the settings folder and update the compose file correctly.

        This tests that the components for each machine have valid bind mounts.
        :param machines_to_test: The machines to test the bind mounts for.
        """
        invalid_bind_mounts = []
        if machines_to_test is None:
            machines_to_test = self.test_machines

        for machine in machines_to_test:
            if self.is_edge_case(machine):
                continue

            machine_info = self.yaml_parser.get_machine_info(machine)
            machine_environment = self.migrator.config_io.get_machine_environment(
                machine
            )
            for component in machine_info.nodes.values():
                source_paths = []
                for bind_mount in component.volumes:
                    source_path_str = bind_mount.split(":")[0]
                    evaluated_source_path_str = self.config_io.evaluate_variables(
                        source_path_str, machine_environment
                    )
                    source_path = Path(evaluated_source_path_str)
                    source_paths.append(source_path)

                invalid_bind_mounts += self.check_volumes(
                    source_paths, component, machine
                )

        assert invalid_bind_mounts == []

    def test_compose_files_are_found(
        self, machines_to_test: list[str] | None = None
    ) -> None:
        """
        Tests that the compose files are found for each machine.
        :param machines_to_test: The machines to test the compose files for.
        """
        if machines_to_test is None:
            machines_to_test = self.test_machines

        for machine in machines_to_test:
            compose_file = self.constants.get_machine_compose_file_path(machine)
            assert compose_file.exists()

            components = self.manager.docker_manager.get_services(machine)
            assert components

    def test_auto_save_files_migrated(self) -> None:
        """
        Tests that the migrator successfully migrates the auto-save files to the new
        directory. By checking if any of the existing machines aren't migrated to the
        new directory.
        """
        invalid_auto_saves = []
        for machine in self.test_machines:
            updated_save_folder = self.constants.get_system_save_folder(machine)

            for _, version_constants in self.version_handler.iter_version_constants():
                # Check if the machine had any saves in any of the previous versions.
                save_folder = version_constants.get_system_save_folder(machine)
                if save_folder.exists() and save_folder != updated_save_folder:
                    invalid_auto_saves.append(save_folder)

        assert invalid_auto_saves == []

    def test_config_files_migrated(self) -> None:
        """
        Tests that the migrator successfully migrates the config files to the new
        directory. By checking if any of the existing machines aren't migrated to the
        new directory.
        """
        invalid_config_files = []
        for machine in self.test_machines:
            updated_config_file = self.constants.get_config_file_path(machine)

            if not updated_config_file.exists():
                invalid_config_files.append(updated_config_file)

        assert invalid_config_files == []

    def test_machine_service_files_migrated(self) -> None:
        """
        Tests that the migrator successfully migrates the machine service files to the
        new directory. By checking if any of the existing machines aren't migrated to
        the new directory.
        """
        invalid_service_files = []
        for machine in self.test_machines:
            service_file = self.constants.get_machine_service_file_path(machine)
            if not service_file.exists():
                invalid_service_files.append(service_file)

        assert invalid_service_files == []

    def test_common_settings_file_migrated(self) -> None:
        """
        Tests that the migrator successfully migrates the common settings file to the
        new directory.
        """
        common_settings_file = self.constants.COMMON_SETTINGS_FILE
        assert common_settings_file.exists()

    def test_migration_machine_is_lowest_version(self) -> None:
        """
        Tests that the migration machine is at the minimum version that the installer
        works on by checking that the version in the migration machine's config file
        is the lowest version in the version handler.
        """
        machine_config_path = (
            self.constants.TEST_DATA_FOLDER
            / "migration-machine"
            / "settings"
            / "migration-machine.config"
        )

        machine_config = self.config_io.load_config(
            "migration-machine", config_path=machine_config_path
        )
        sorted_versions = self.version_handler.get_versions()

        assert machine_config["VERSION"] == sorted_versions[0]

    def test_machines_with_motion_dockers_have_daily_auto_saves(self) -> None:
        """
        Tests that the machines with motion dockers have daily auto saves.
        This is to ensure that the machines are set up correctly for the new version.
        """
        missing_auto_saves = defaultdict(set)
        for machine in self.test_machines:
            self.manager.select_machine(machine)
            start_up_files = self.manager.get_motion_docker_startup_files()

            for start_up_file in start_up_files:
                contents = start_up_file.read_text()

                if VersionUpdater_1_0_0.DAILY_AUTO_SAVE_COMMAND not in contents:
                    missing_auto_saves[machine].add(start_up_file)

        assert missing_auto_saves == {}

    @staticmethod
    def get_missing_sleep_commands(motion_file: Path) -> set[int]:
        """
        Checks if the motion file has the sleep command after the micro-stepping
        :param motion_file: The motion file to check for the sleep command.
        :return: The line numbers of the lines that are missing the sleep command,
            after a micro-stepping command.
        """
        contents = motion_file.read_text().splitlines()

        command_indexes = find_text(
            VersionUpdater_1_0_0.MICROSTEPPING_COMMAND_ARG,
            contents,
            match_all_occurrences=True,
        )

        missing_lines = set()
        for index in command_indexes:
            # Check if the next line contains the sleep command
            next_line_index = index + 1
            # If the next line index is out of bounds, we consider it missing
            if not next_line_index < len(contents):
                missing_lines.add(index)

            command_to_check = VersionUpdater_1_0_0.SLEEP_COMMAND.strip()
            if contents[index].startswith("#"):
                command_to_check = "# " + command_to_check

            if not command_to_check == contents[next_line_index].strip():
                missing_lines.add(index)

        return missing_lines

    def test_machines_have_sleep_after_micro_stepping(self) -> None:
        """
        Tests that the machines have the sleep after micro-stepping command in their
        motion docker startup files.

        This is to ensure that the all the microstepping values are properly set and a
        sleep command seems to make this work consistently
        """
        missing_sleep_commands = recursive_default_dict()
        for machine in self.test_machines:
            self.manager.select_machine(machine)
            start_up_files = self.manager.get_motion_docker_startup_files()

            for start_up_file in start_up_files:
                missing_lines = self.get_missing_sleep_commands(start_up_file)
                if missing_lines:
                    missing_sleep_commands[machine][start_up_file] = missing_lines

        assert missing_sleep_commands == {}

    def test_qd_calibrate_variation_files_exist(self) -> None:
        """
        Tests that the qd_calibrate variation files exist for all machines that have
        the qd_calibrate component.
        """
        missing_variation_files = set()
        for machine in self.test_machines:
            self.manager.select_machine(machine)
            if (
                ComponentType.QD_CALIBRATE.value
                not in self.manager.machine.component_dict
            ):
                continue

            components_folder = self.constants.get_machine_components_folder(machine)
            qd_calibrate_folder = components_folder / "qd_calibrate"

            for file in VersionUpdater_1_0_0.QD_CALIBRATE_VARIATIONS:
                variation_file = qd_calibrate_folder / file
                if not variation_file.exists():
                    missing_variation_files.add(variation_file)

        assert missing_variation_files == set()

    def test_qd_xml_path_is_correct_version(self) -> None:
        failing_machines = recursive_default_dict()
        for machine in self.test_machines:
            self.manager.select_machine(machine)
            if not self.manager.machine.get_component(ComponentType.QD.value):
                continue

            self.save_load_manager.source_dir = machine
            pv_value = self.save_load_manager.read_autosave_pv(
                ComponentType.QD,
                "auto_settings.sav",
                VersionUpdater_1_0_0.QD_ATTRIBUTE_PV,
            )
            if pv_value is None:
                continue

            expected_version = (
                f"areaDetector-{VersionUpdater_1_0_0.AREA_DETECTOR_VERSION}"
            )
            if expected_version not in pv_value:
                failing_machines[machine] = pv_value

        assert failing_machines == {}

    def test_apx1_is_sigray_base_version(self) -> None:
        bad_machines = set()
        for machine in self.test_machines:
            self.manager.select_machine(machine)

            for component in self.manager.machine.components:
                if (
                    component.standard_service_name == "apx1"
                    and component.group_name != "sigray_base"
                ):
                    bad_machines.add(machine)

        assert bad_machines == set()

    def test_andor_is_sigray_base_version(self) -> None:
        bad_machines = set()
        for machine in self.test_machines:
            self.manager.select_machine(machine)

            for component in self.manager.machine.components:
                if (
                    component.standard_service_name == "andor"
                    and component.group_name != "sigray_base"
                ):
                    bad_machines.add(machine)

        assert bad_machines == set()

    def test_z_detector_support_added_to_motion_startup(self) -> None:
        """
        Tests that the motion startup files have the z_detector support added.
        """
        missing_z_detector_support = defaultdict(set)
        for machine in self.test_machines:
            self.manager.select_machine(machine)
            start_up_files = self.manager.get_motion_docker_startup_files(
                [ComponentType.PXM1]
            )

            for start_up_file in start_up_files:
                contents = start_up_file.read_text()

                if VersionUpdater_1_0_0.Z_DETECTOR_COMMAND not in contents:
                    missing_z_detector_support[machine].add(start_up_file)

        assert missing_z_detector_support == {}


@dataclass
class MigrationVariationInfo:
    """
    A dataclass for holding basic info about a component and it's associated variation
    key.
    """

    name: str
    variation_key: str


@dataclass
class MigrationMachineCommonFiles:
    """
    A dataclass that holds the information about the defect and hdf5 folders for each
    component the test machine has.
    """

    defect_info: list[MigrationVariationInfo] = field(init=False)
    hdf5_info: list[MigrationVariationInfo] = field(init=False)
    all_common_info: list[MigrationVariationInfo] = field(init=False)

    def __post_init__(self):
        self.defect_info = [
            MigrationVariationInfo("photonic", "PHOTONIC_SERIAL"),
            MigrationVariationInfo("ximea", "XIMEA_SERIAL"),
            MigrationVariationInfo("shadobox", "SBOX_SN"),
            MigrationVariationInfo("eiger", "EIGER_SERIAL"),
        ]

        self.hdf5_info = [
            MigrationVariationInfo("ximea", "MACHINE"),
            MigrationVariationInfo("shadobox", "SHADOBOX_VARIATION"),
            MigrationVariationInfo("eiger", "MACHINE_SERIAL"),
            MigrationVariationInfo("tucsen", "TUCSEN_VARIATION"),
            MigrationVariationInfo("photonic", "PHOTONIC_VARIATION"),
        ]

        self.all_common_info = self.defect_info + self.hdf5_info


@pytest.mark.deploy
class TestMigrator(TestMachinesMigrated):
    """
    Copies over a test repository from build1 and runs migration on it to the latest
    version.
    We then run the inherited tests on the migrated test repository to check that the
    migration was successful.
    """

    _build_test_folder = Path("/mnt/build1/Test Repositories/cider-dockers")
    _new_repository_name = "cider-new"
    _test_machine_info = MigrationMachineCommonFiles()

    @classmethod
    def setUpClass(cls) -> None:
        local_root_path = Path(__file__).parent.parent.parent

        cls.tmp_dir = tempfile.TemporaryDirectory()
        cls.tmp_dir_path = Path(cls.tmp_dir.name)

        # Copy the test repository to a temporary directory.
        cls.cider_root_path = cls.tmp_dir_path / cls._build_test_folder.name
        shutil.copytree(cls._build_test_folder, cls.cider_root_path)

        cls.copy_migration_machine(local_root_path)

        # Copy the local root path to the temporary directory
        cls.new_repository_path = cls.tmp_dir_path / cls._new_repository_name
        shutil.copytree(
            local_root_path,
            cls.new_repository_path,
            symlinks=True,
            ignore_dangling_symlinks=True,
        )

        cls.constants = PathConstants(root_path=cls.cider_root_path)
        cls.new_repo_constants = PathConstants(root_path=cls.new_repository_path)

        os.environ["CIDER_REPO"] = str(cls.cider_root_path)

        config_io = ConfigIO(constants=cls.constants)
        cls.script_adapter = ScriptAdapter(config_io)

        cls.migration_output_path = cls.tmp_dir_path / "migration_changes"
        cls.migrator = CiderMigrator(
            root_path=cls.cider_root_path,
            output_folder=cls.migration_output_path,
            skip_base_files=True,
        )

        cls.migrator.config_manager.select_machine("migration-machine")
        cls.test_machines = ["migration-machine"]
        cls.remove_existing_machines()

        cls.migrator.update_machines(cls.test_machines)
        shutil.copytree(
            cls.migration_output_path, cls.new_repository_path, dirs_exist_ok=True
        )

        cls.post_updater = PostUpdater(root_path=cls.new_repository_path)
        cls.post_updater.post_update_machines(cls.test_machines)

        # Clear the service cache to allow services to be re-made when running tests
        # using their updated versions if any.
        cls.migrator.machine_migrator.yaml_parser.visited_services.clear()

        cls.update_constants()
        config_manager = cls.post_updater.machine_file_migrator.config_manager
        cls.migrator.machine_migrator.save_load_manager.config_manager = config_manager

        cls.migrator.manager.select_machine("migration-machine")

    @classmethod
    def tearDownClass(cls):
        cls.tmp_dir.cleanup()

    @classmethod
    def update_constants(cls) -> None:
        """
        Updates the constants to the new repository's constants.
        This is needed to ensure that the tests run with the correct constants.
        """
        cls.constants = cls.new_repo_constants
        cls.migrator.constants = cls.constants

    @classmethod
    def get_machine_folder(cls, machine: str) -> Path:
        """
        Version specific method to get the machine folder for a given machine.
        :param machine: The machine's serial number.
        :return: The path to the machine's folder.
        """
        return cls.new_repo_constants.get_machine_settings_folder(machine)

    @classmethod
    def find_common_files(cls, machine_name: str) -> list[Path]:
        """
        Finds the defect and hdf5 folders for the given machine.
        :param machine_name: The machine to find it associated defect and hdf5
         folders for.
        :return: The list of found defect and hdf5 folders.
        """
        previous_constants = cls.migrator.constants
        services = cls.migrator.manager.docker_manager.get_services(machine_name)
        machine_environment = cls.migrator.config_io.get_machine_environment(
            machine_name
        )

        cls.migrator.constants = cls.new_repo_constants

        found_common_files = []

        for component_info in cls._test_machine_info.all_common_info:
            if component_info.name not in services:
                continue

            key_value = machine_environment.get(component_info.variation_key)
            evaluated_key = cls.migrator.config_io.evaluate_variables(
                key_value, machine_environment
            )

            found_folders = [
                path
                for path in cls.new_repository_path.rglob(
                    f"{component_info.name}/**/{evaluated_key}"
                )
                if not any([parent.is_symlink() for parent in path.parents])
                and not path.is_symlink()
            ]

            assert len(found_folders) == 1

            found_common_files.append(found_folders[0])

        cls.migrator.constants = previous_constants

        return found_common_files

    @classmethod
    def remove_existing_machines(cls) -> None:
        """
        Removes the local files for the test machines in order to make the tests fail
        if the migration and post updates do not work properly.
        """
        for machine in cls.test_machines:
            for common_file in cls.find_common_files(machine):
                if common_file.is_dir():
                    shutil.rmtree(common_file)
                else:
                    common_file.unlink()

            machine_folder = cls.get_machine_folder(machine)
            if machine_folder.exists():
                shutil.rmtree(machine_folder)

    @classmethod
    def copy_migration_machine(cls, local_root: Path) -> None:
        """
        Copies the migration machine to the new repository.
        This is needed to ensure that the tests run with the correct machine.
        """
        machine_files = local_root / "tests" / "data" / "migration-machine"
        shutil.copytree(machine_files, cls.cider_root_path, dirs_exist_ok=True)

    def test_migration_machine_is_selected(self) -> None:
        """
        Tests that the migration machine is selected in the migrator's config manager.
        Useful for making sure that the tests run on the correct machine.
        """
        assert self.migrator.config_manager.serial_number == "migration-machine"

    def test_checkpoint_files_exist(self) -> None:
        missing_files = defaultdict(list)
        for component in self.manager.machine.component_names:
            files = self.save_load_manager.get_checkpoint_files(component)
            for file in files:
                if not file.exists():
                    missing_files[component].append(file)

        assert missing_files == {}
