import pathlib

import pytest
from coverage.debug import os

from cider.core.config_io import ConfigIO
from cider.core.constants import PathConstants
from cider.core.docker_component import DockerComponent
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.core.utils.test_utils import compare_dicts
from cider.model.docker_component import DockerComponentModel


class TestDockerComponent:
    TAG = os.environ["TAG"]
    cider_repo = PathConstants()._cider_root
    ioc_data = pathlib.Path(os.getenv("IOC_DATA"))

    def setup_class(self):
        self.config_io = ConfigIO()
        self.script = ScriptAdapter(self.config_io)
        self.current_machine = self.config_io.get_current_machine()

        operate_machine = OperateMachine(self.script)
        self.machine_selector = MachineSelector(operate_machine)
        self.machine_creator = MachineCreator(self.machine_selector)
        self.machine_serial = "mx-4127"
        self.evaluated_settings = (
            self.machine_selector.operate_machine.get_evaluated_environment(
                self.machine_serial
            )
        )

    def setup_method(self):
        self.service_name = "pxm1"
        group = "sigray_base"
        self.yml_component = self.machine_selector.yaml_parser.get_yaml_component(
            self.service_name, group
        )
        self.component = DockerComponent(
            self.yml_component,
            self.machine_serial,
            self.machine_creator,
            self.evaluated_settings,
        )

    # TODO: Try with invalid config

    def test_container_name_is_correct(self):
        assert self.component.container_name == self.service_name

    # TODO: Evaluate variables that run commands
    @pytest.mark.skip("We cannot currently evaluate variables that run commands")
    def test_image_is_correct(self):
        assert self.component.image == f"sigray/pxm1:{self.TAG}-gen2"

    def test_component_folder_is_correct(self):
        assert (
            self.component.component_folder
            == self.cider_repo / "components/sigray_base"
        )

    def test_build_context_is_correct(self):
        assert (
            self.component.build_context
            == self.config_io.constants.COMPONENTS_FOLDER / "pxm1/gen2"
        )

    def test_compose_file_is_correct(self):
        assert (
            self.component.compose_file
            == self.component.component_folder / "compose.yml"
        )

    def test_common_compose_file_is_correct(self):
        assert (
            self.component.common_compose_file
            == self.component.component_folder / "common-services.yml"
        )

    def test_dockerfile_is_correct(self):
        assert (
            self.component.dockerfile
            == self.component.component_folder / "Dockerfile.pxm1"
        )

    def test_build_files_are_correct(self):
        # assert len(self.component.build_files) == 5
        common_context = self.component.additional_contexts["common"]
        iocs_context = self.component.additional_contexts["iocs"]
        files = {
            common_context / "meer_usb.iocsh",
            common_context / "st.cmd.tomoscan",
            common_context / "start_iocs.sh",
            common_context / "start_tomoscan_prisma.py",
            common_context / "tomoScan.substitutions",
            self.component.build_context / "post.cfg",
            self.component.build_context / "postprocess_flat_and_dark.py",
            self.component.build_context / "srps.txt",
            iocs_context / "pxm1_gen2",
            iocs_context / "tomoscan",
        }
        # TODO: Check for additional build contexts
        assert files == self.component.build_files
        # TODO: Only include files used by the Dockerfile

    def test_run_files_are_correct(self):
        # Check that the cider run files are present
        variation_files = {
            "auto_positions.req",
            "auto_settings.req",
            "st.cmd",
            "srps.txt",
        }
        variation_folder = self.component.get_variation_folder()
        variation_files = {variation_folder / folder for folder in variation_files}

        assert variation_files.issubset(self.component.run_files)

        # Check that the files in IOC_DATA are present
        ioc_data_files = {
            "pxm1/autosave",
            "pxm1/iocInfo",
            "tomoscan/autosave",
            "tomoscan/iocInfo",
        }
        ioc_data_files = {self.ioc_data / folder for folder in ioc_data_files}
        assert ioc_data_files.issubset(self.component.run_files)

    def test_get_missing_run_files_returns_empty_list(self):
        assert self.component.get_missing_run_files() == set()

    def test_get_variation_returns_all_variations_for_that_component(self):
        product_group_prefixes_using_this_component = {"mx", "ql", "src"}
        expected_variations_subset = set()
        for machine in self.machine_creator.existing_machines:
            prefix = machine.split("-")[0]
            if prefix in product_group_prefixes_using_this_component:
                expected_variations_subset.add(machine)

        exceptions = {"mx-4122", "src-am01"}
        expected_variations_subset -= exceptions

        variations = self.component.variations
        assert expected_variations_subset.issubset(variations)

    @pytest.mark.parametrize(
        "variable, expected, set_by_machine",
        [("PXM1_GEN2_VARIATION", "mx-4127", True), ("PXM1_PREFIX", "", False)],
        ids=["Variable set by machine", "Variable set by common environment file"],
    )
    def test_environment_variables_evaluate_correctly(
        self, variable: str, expected: str, set_by_machine: bool
    ) -> None:
        self.machine_creator.load_machine_settings(self.machine_serial)
        variable_in_machine_settings = variable in self.machine_creator.settings
        assert variable_in_machine_settings == set_by_machine

        actual = self.component.environment_variables[variable]
        assert actual == expected


class TestDockerComponentBuildFiles:
    TAG = os.environ["TAG"]
    cider_repo = PathConstants()._cider_root
    ioc_data = pathlib.Path(os.getenv("IOC_DATA"))
    DISPLAY = os.environ.get("DISPLAY", "$DISPLAY")

    def setup_class(self):
        self.config_io = ConfigIO()
        self.script = ScriptAdapter(self.config_io)
        self.current_machine = self.config_io.get_current_machine()

        self.manager = OperateMachine(self.script)
        self.machine_selector = MachineSelector(self.manager)
        self.machine_creator = MachineCreator(self.machine_selector)

        self.test_machine = "mx-4127"
        machine_info = self.machine_selector.yaml_parser.get_machine_info(
            self.test_machine
        )
        self.evaluated_settings = self.manager.get_evaluated_environment(
            self.test_machine
        )
        component = machine_info.nodes["shadobox"]
        self.component = DockerComponent(
            component, self.test_machine, self.machine_creator, self.evaluated_settings
        )

    def test_build_files_are_correct(self):
        assert len(self.component.build_files) == 3
        files = {
            self.component.build_context / "camera_properties.iocsh",
            pathlib.Path(self.component.additional_contexts["iocs"]) / "adteledyne",
            self.component.build_context / "DALSA",
        }
        assert files == self.component.build_files

    def test_environment_variables_are_correct(self):
        files = {
            "SHADOBOX_VARIATION": "mx-4127",
            "SBOX_SN": "2315837375",
            "SRC_SAM_MTR": "DMC01:A",
            "SAM_DET_MTR": "DMC02:A",
            "ANDOR_X": "DMC02:D",
            "START_SIMDET": "false",
            # Inherited from common-base-container
            "DISPLAY": self.DISPLAY,
        }

        differences = compare_dicts(files, self.component.environment_variables)
        assert not differences

    def test_variables_in_build_files_are_resolved(self) -> None:
        component_with_build_args = "photonic"
        group = "sigray_base"
        yml_component = self.machine_selector.yaml_parser.get_yaml_component(
            component_with_build_args, group
        )
        component = DockerComponent(
            yml_component,
            self.test_machine,
            self.machine_creator,
            self.evaluated_settings,
        )

        unevaluated_files = set()
        for file in component.build_files:
            if "$" in str(file):
                unevaluated_files.add(file)

        assert (
            not unevaluated_files
        ), f"Found unevaluated variables in build files: {unevaluated_files}"


class TestDockerComponentModel:
    @pytest.fixture(autouse=True)
    def setup(self, constants, tmp_path):
        self.constants = constants

        # Set the path to the config_file to check
        self.config_file = constants.get_config_file_path("mx-4127")
        # Read the config file before the test
        self.config_file_text = self.config_file.read_text()

        # Select machine
        config_io = ConfigIO(constants)
        script_runner = ScriptAdapter(config_io)

        # Set up DockerComponent
        self.test_component = "shadobox"
        self.docker_manager = OperateMachine(script_runner)
        machine_selector = MachineSelector(self.docker_manager)
        self.machine_creator = MachineCreator(machine_selector)
        machine = "mx-4127"
        self.machine_creator.select_machine(machine)

        component = machine_selector.yaml_parser.get_yaml_component(
            self.test_component, "sigray_base"
        )

        evaluated_settings = self.docker_manager.get_evaluated_environment(machine)
        self.context = DockerComponent(
            component, machine, self.machine_creator, evaluated_settings
        )
        self.model = DockerComponentModel(self.context)

        # Get length of settings before test
        self.previous_settings_len = len(self.machine_creator.settings)

    def test_updates_existing_setting(self):
        """
        Tests that the update method is able to update the existing correctly in the
        settings of the classes and the config file
        """
        setting_to_change = "SRC_SAM_MTR"
        assert setting_to_change in self.machine_creator.settings
        test_value = "TEST_VALUE"

        self.model.update_values(setting_to_change, test_value)

        # Test settings and environment variables have been updated
        assert len(self.machine_creator.settings) == self.previous_settings_len

        common_setting = "SHADOBOX_VARIATION"
        self.check_setting_is_updated(
            setting_to_change, test_value, self.config_file_text, common_setting
        )

    def test_updates_new_setting(self):
        """
        Tests updating a setting not present in the config file with a value,
        and checking that it is added to the settings after our operation.
        """
        setting_to_change = "NEW_SETTING"
        assert setting_to_change not in self.machine_creator.settings
        test_value = "NEW_VALUE"

        common_setting = "SHADOBOX_VARIATION"

        self.model.update_values(setting_to_change, test_value)

        # Make sure that the new setting is in the updated settings
        assert len(self.machine_creator.settings) == self.previous_settings_len + 1
        assert setting_to_change in self.machine_creator.settings
        assert setting_to_change in self.model.environment_variables

        # Test settings and environment variables have been updated
        self.check_setting_is_updated(
            setting_to_change, test_value, self.config_file_text, common_setting
        )

    def check_setting_is_updated(
        self,
        setting_to_change: str,
        test_value: str,
        config_file_text: str,
        common_setting: str,
    ) -> None:
        assert self.machine_creator.settings[setting_to_change] == test_value
        assert self.model.environment_variables[setting_to_change] == test_value

        # Check that config file has changed
        new_config_file_text = self.config_file.read_text()
        setting_to_look_for = f'{setting_to_change}="{test_value}"'
        assert (
            new_config_file_text != config_file_text
            and setting_to_look_for in new_config_file_text
        )

        # Test that common_settings that weren't changed aren't added to the list.
        assert common_setting not in self.machine_creator.settings

    def test_updates_common_setting(self):
        """
        Tests updating a setting that is in the Docker_env.list with the same value and
        checking that it doesn't get added to the machine creators variables.
        """
        common_settings = self.machine_creator.common_settings
        setting_to_change = "SHADOBOX_VARIATION"
        assert setting_to_change in common_settings

        test_value = common_settings[setting_to_change]
        evaluated_test_value = self.machine_creator.evaluate_current_machine_variable(
            test_value
        )

        len_previous_settings = len(self.machine_creator.settings)
        self.model.update_values(setting_to_change, evaluated_test_value)

        # Test settings and environment variables have been updated
        assert len(self.machine_creator.settings) == len_previous_settings
        assert (
            self.model.environment_variables[setting_to_change] == evaluated_test_value
        )
