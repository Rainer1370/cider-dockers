from collections import namedtuple
from copy import deepcopy
from pathlib import Path

import pytest
import yaml

from cider.core.config_io import ConfigIO
from cider.core.constants import ComponentType, PathConstants
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import NullMachineSelector
from cider.core.utils.environment_variable_names import EnvironmentVariableNames
from cider.core.utils.test_utils import compare_dicts

test_machine = "test"


# TODO CS-559: Remove when we have a method for creating a machine OR are able to
# select machines that don't exist yet.
def create_temp_machine(
    machine: str, machine_to_clone: str, machine_creator: MachineCreator
) -> None:
    """
    Create a temporary machine for tests to select.
    :param machine: Name of the machine we want to create
    :param machine_creator: Handles machine settings
    :param machine_to_clone: Machine whose settings we want to copy
    """
    # Create test.config that uses the test machine compose file
    machine_creator.serial_number = machine
    machine_creator.load_machine_settings(machine_to_clone)
    machine_creator.settings["MACHINE"] = machine
    machine_creator.settings["MACHINE_SERIAL"] = machine
    machine_creator.save_config()

    constants = machine_creator.config_io.constants
    compose_file = constants.get_machine_compose_file_path(machine)
    compose_file.parent.mkdir(exist_ok=True)
    compose_file.touch()

    service_file = constants.get_machine_service_file_path(machine)
    service_file.touch()


class TestDockerComposeFileManager:
    @pytest.fixture(autouse=True)
    def setup(self, constants):
        config_io = ConfigIO(constants)
        script_runner = ScriptAdapter(config_io)

        self.docker_manager = OperateMachine(script_runner)
        machine_selector = NullMachineSelector(self.docker_manager)
        self.config_manager = MachineCreator(machine_selector)
        self.manager = DockerComposeFileManager(self.config_manager)

        # Add this so that the relative paths in the machine's compose files
        # resolves to match the test
        constants._cider_root = constants.SETTINGS_FOLDER.parent

        create_temp_machine(test_machine, "", self.config_manager)
        self.manager.select_machine(test_machine)

    def test_all_components_build_on_sigray_base(self) -> None:
        components_without_group_names = {"flir"}
        expected_components = set(self.manager.group_dict.keys())
        expected_components.update(components_without_group_names)

        components_to_ignore = {
            "epics",
            "excillum",
            "imagej",
            "qd_calibrate",
            "sigray_base",
        }
        components_implemented_with_different_names = {
            "manta",  # Implemented as manta-align and manta-safety
            "meer",  # Implemented as meer-tcp and meer-usb
            "xrf1",  # Implemented as xrf1-attomap-310 and xrf1-attomap-200
            "andor",  # Implemented as andor-gen1, andor-gen2, andor-cmos
        }
        components_not_yet_implemented = {
            "aravis",  # TODO CS-745: Remove when implemented
        }
        components_to_ignore |= components_implemented_with_different_names
        components_to_ignore |= components_not_yet_implemented

        expected_components -= components_to_ignore

        sigray_base_components = set(self.manager.group_dict["sigray_base"].keys())
        components_not_on_sigray_base = expected_components.difference(
            sigray_base_components
        )
        assert components_not_on_sigray_base == set()

    def test_get_component_definition_for_machine_returns_the_correct_dictionary(
        self, constants
    ):
        file_path = "../../../components/pxm1/compose.yml"
        expected_definition = {
            "pxm1": {
                "container_name": "pxm1",
                "extends": {
                    "file": file_path,
                    "service": "pxm1-gen2-iocs",
                },
            }
        }

        actual_definition = self.manager.get_component_definition_for_machine(
            "pxm1-gen2-iocs"
        )
        assert actual_definition == expected_definition

    def test_get_component_definition_for_machine_returns_none_if_the_service_does_not_exist(  # noqa
        self,
    ):
        actual_definition = self.manager.get_component_definition_for_machine(
            "non_existent_service"
        )
        assert actual_definition == {}

    def test_get_component_definition_for_machine_of_component_from_sigray_base_returns_the_correct_definition(  # noqa
        self, constants
    ):
        file_path = "../../../components/sigray_base/compose.yml"
        expected_definition = {
            "medm": {
                "container_name": "medm",
                "extends": {
                    "file": file_path,
                    "service": "medm",
                },
            }
        }
        actual_definition = self.manager.get_component_definition_for_machine(
            "medm", group_name="sigray_base"
        )
        assert actual_definition == expected_definition

    def test_machine_has_the_correct_components(self):
        expected_components = {"archiver", "qd-calibrate", "sigray-base"}
        for component in expected_components:
            self.manager.add_component(component)

        actual_components = self.manager.machine.node_names
        assert actual_components == expected_components

    def test_get_compose_file_path_returns_the_correct_path(self, constants):
        machine = "mx-4127"
        self.manager.select_machine(machine)
        actual_path = self.manager.get_machine_compose_file_path()
        expected_path = (
            self.manager.constants.MACHINE_SETTINGS_FOLDER / f"{machine}/compose.yml"
        )
        assert actual_path == expected_path

    def test_get_component_group_returns_the_group_with_its_variations_and_dependencies(
        self,
    ):
        sigray_ioc_deps = {"sigray-base", "sigray-iocs"}
        expected_group = {
            "flir": sigray_ioc_deps,
            "mcdaq": sigray_ioc_deps,
            "sigray-base": set(),
            "sigray-iocs": {"sigray-base"},
            "medm": sigray_ioc_deps,
            "qd": sigray_ioc_deps,
            "tucsen": sigray_ioc_deps,
            "ximea": {"sigray-base", "sigray-iocs", "aravis-base"},
        }
        actual_group = self.manager.group_dict["sigray_base"]
        assert actual_group == expected_group

    # TODO CS-559: Remove this test when we have a method for creating a machine
    def test_add_component_creates_a_machine_compose_file_if_it_does_not_exist(
        self,
    ):
        self.manager.get_component_definition_for_machine("archiver")
        test_file = self.manager.get_machine_compose_file_path()
        assert not test_file.exists()

        self.manager.add_component("archiver")
        assert test_file.exists()

    @pytest.mark.parametrize(
        "components",
        [["archiver-old"], ["archiver-old", "qd-calibrate"]],
        ids=[
            "single component",
            "two components without dependencies",
        ],
    )
    def test_add_component_adds_the_correct_yml_definition_to_the_machine_compose_file(
        self, components: list[str]
    ):
        expected_definition = {"services": {}}

        for component in components:
            self.manager.add_component(component)

            # Create our expected definition
            component_definition = self.manager.get_component_definition_for_machine(
                component
            )
            expected_definition["services"].update(component_definition)

        actual_definition = self.manager.machine.yml_dict
        assert actual_definition == expected_definition

    def test_add_component_appends_to_the_existing_machine_instead_of_replacing_everything(  # noqa
        self,
    ):
        components = [
            ["archiver", "archiver"],
            ["spinview", "spinview"],
        ]

        for component in components:
            self.manager.add_component(component[0])

        expected_components = {"archiver", "spinview"}
        actual_components = self.manager.machine.node_names

        # Checking subset because we're ignoring dependencies
        assert expected_components.issubset(actual_components)

    def test_add_component_also_adds_dependencies(self):
        service_with_dependency = "ximea"
        self.manager.add_component(service_with_dependency)

        component = self.manager.dependency_graph.get_component_node(
            service_with_dependency
        )
        dependencies = component.dependencies
        expected_components = {service_with_dependency}
        expected_components.update(dependencies)

        components = self.manager.machine.node_names
        assert components == expected_components

    def test_add_component_overwrites_components_with_the_same_service_name(self):
        # Note that they have the same names, but different groups
        components = [
            ["medm", "sigray_base"],
            ["medm-old", "medm"],
        ]

        for component in components:
            self.manager.add_component(*component)

        actual_components = self.manager.machine.node_names
        expected_components = {"medm-old"}

        assert expected_components.issubset(actual_components)

    def test_remove_docker_removes_the_component_from_the_machine_compose_file(
        self,
    ):
        components_to_add = ["tucsen", "shadobox"]
        for component in components_to_add:
            self.manager.add_component(component)

        # Remove the first component so we can reuse the final component definition
        # for our expected result
        self.manager.remove_component(components_to_add[0])

        actual_components = self.manager.machine.node_names

        # Checking a subset because we're ignoring dependencies
        expected_components = {components_to_add[1]}
        assert expected_components.issubset(actual_components)

    def test_remove_component_removes_dependencies(self):
        self.manager.add_component("pxm1-gen2-iocs")
        self.manager.remove_component("pxm1")

        actual_components = self.manager.machine.node_names
        assert actual_components == set()

    def test_remove_component_does_nothing_if_machine_does_not_have_the_component(
        self,
    ):
        self.manager.remove_component("non_existent_service")

    def test_remove_component_does_not_remove_shared_dependencies(self):
        # Grab nodes with the same dependency
        node_name = "sigray-base"
        graph_handler = self.manager.dependency_graph
        components_to_add = list(
            graph_handler.get_dependent_nodes(graph_handler.component_graph, node_name)
        )
        assert len(components_to_add) >= 2

        for component in components_to_add:
            self.manager.add_component(component.service_name)

        # Remove one of the components
        component_to_remove = components_to_add[0]
        node = self.manager.dependency_graph.get_component_node(node_name, node_name)
        assert component_to_remove != node

        self.manager.remove_component(component_to_remove.service_name)
        actual_components = self.manager.machine.node_names

        # The dependency should still be in the machine
        assert "sigray-base" in actual_components

    def test_changing_machines_updates_the_selected_dockers(self):
        # Current machine has some components
        components_to_add = [["archiver", "archiver"], ["qd-calibrate", "qd_calibrate"]]
        for component in components_to_add:
            self.manager.add_component(component[0])

        self.manager.select_machine(test_machine)

        components = sorted(self.manager.machine.component_names)

        expected_components = sorted(["archiver", "sigray-base", "qd-calibrate"])
        assert components == expected_components

        # Next machine has no components
        test2_machine = "test2"
        create_temp_machine(test2_machine, "", self.config_manager)
        self.manager.select_machine(test2_machine)
        assert self.manager.current_components == []

    def test_replicating_machines_adds_components_from_the_same_groups(self):
        machine = "mx-4127"
        self.manager.select_machine(machine)

        nodes = deepcopy(self.manager.machine.nodes)

        # TODO CS-667: Remove this logic when depends_on is removed from all machines.
        # Add the motion node first so that nodes that depend on it can find it.
        motion_node = self.manager.machine.get_motion_component_node()
        if motion_node and motion_node in nodes:
            nodes.discard(motion_node)
        self.manager.add_component(motion_node.service_name, motion_node.group_name)

        for node in nodes:
            self.manager.add_component(node.service_name, node.group_name)

        nodes.add(motion_node)

        actual_nodes = self.manager.machine.nodes
        bad_nodes = nodes.symmetric_difference(actual_nodes)
        assert bad_nodes == set(), f"Bad nodes: {[str(node) for node in bad_nodes]}"

    def test_adding_components_from_a_machine_replicates_its_compose_file(self):
        self.manager.select_machine("mx-4127")
        nodes_to_add = self.manager.machine.nodes
        expected_machine = self.manager.machine.yml_dict

        self.manager.select_machine(test_machine)
        for node in nodes_to_add:
            self.manager.add_component(node.service_name, node.group_name)

        actual_machine = self.manager.machine.yml_dict
        differences = compare_dicts(actual_machine, expected_machine, num_recursions=1)
        assert not differences

    def test_adding_components_with_multiple_ports_adds_both_to_addr_list(self) -> None:
        self.manager.add_component("mcdaq")
        expected_ports = ["MCDAQ_E1608_PORT", "MCDAQ_ETC_PORT"]
        epics_addr_list = self.config_manager.settings.get(
            EnvironmentVariableNames.PORT_LIST, ""
        )
        assert all(port in epics_addr_list for port in expected_ports)

    def test_all_components_have_a_component_type(self) -> None:
        all_nodes = self.manager.dependency_graph.get_all_nodes()

        bad_nodes = set()
        for node in all_nodes:
            component_type = self.manager.machine.get_component_type_for_medm(node)
            if component_type is not None:
                continue

            name = self.manager.machine.get_component_type_name(node)
            if self.manager.medm_io.should_ignore_component(name):
                continue

            bad_nodes.add(node)

        assert bad_nodes == set()

    def test_component_types_are_not_in_the_ignore_list(self) -> None:
        all_nodes = self.manager.dependency_graph.get_all_nodes()

        bad_nodes = set()
        for node in all_nodes:
            component_type = self.manager.machine.get_component_type_for_medm(node)
            if component_type is None:
                continue

            name = self.manager.machine.get_component_type_name(node)
            should_ignore = self.manager.medm_io.should_ignore_component(name)

            if component_type and should_ignore:
                bad_nodes.add(node)

        assert bad_nodes == set()

    def test_all_components_can_be_added(self) -> None:
        self.manager.add_all_components()

    def test_all_components_have_medm_files(self) -> None:
        self.manager.add_all_components()

        components_missing_medm_files = set()
        for medm_component in self.manager.medm_io.all_components:
            if not medm_component.files:
                components_missing_medm_files.add(medm_component.type)

        expected_components_without_files = {
            ComponentType.ARCHIVER,
            ComponentType.QD_CALIBRATE,
            ComponentType.SPINVIEW,
            ComponentType.ZEBRA,
        }
        components_missing_medm_files.difference_update(
            expected_components_without_files
        )
        assert components_missing_medm_files == set()

    def test_all_components_can_be_removed(self) -> None:
        bad_components = set()
        for node in self.manager.dependency_graph.get_all_nodes():
            self.manager.add_component(node.service_name, node.group_name)
            self.manager.remove_component(node.standard_service_name)

            # Check if the machine has leftover components from adding the current node
            leftover_components = set(self.manager.machine.nodes)
            current_bad_components = leftover_components.difference(bad_components)
            if current_bad_components:
                bad_components.add(node)

        assert bad_components == set()

    def test_all_components_can_be_removed_at_once(self) -> None:
        self.manager.add_all_components()
        for component in self.manager.dependency_graph.get_all_nodes():
            self.manager.remove_component(component.standard_service_name)

        leftover_components = self.manager.machine.components
        assert leftover_components == []

    @pytest.mark.parametrize(
        "service_name",
        ["pxm1", "manta-align"],
        ids=["normal component", "standard name does not match service name"],
    )
    def test_update_node_creates_a_new_component(self, service_name: str) -> None:
        group = "sigray_base"
        self.manager.add_component(service_name, group)
        node = self.manager.dependency_graph.get_component_node(service_name, group)

        component = self.manager._current_components_dict[node.standard_service_name]
        self.manager.update_node(component.name, component.group_name)
        new_node = self.manager._current_components_dict[node.standard_service_name]

        assert id(component) != id(new_node)

    def test_update_abstract_node_does_not_raise_an_error(self) -> None:
        node_ids = ("common-base-container", "sigray_base")
        self.manager.update_node(*node_ids)
        assert True

    def test_export_image_creates_a_tar_file(self, tmpdir) -> None:
        self.manager.select_machine("offline-dockers")
        service = "busybox"
        new_tag = "test"
        result = self.manager.machine.export_image(
            service,
            new_tag=new_tag,
            destination_folder=Path(tmpdir),
            should_build=False,
        )

        new_image = f"{service}:{new_tag}"
        has_tag = self.manager.machine.docker_manager.image_exists(new_image)
        self.manager.machine.docker_manager.remove_tag(new_image)

        assert has_tag

        file = result.value
        assert file.exists()
        assert file.name == f"{service}.tar"

    def test_export_image_fails_for_invalid_components(self) -> None:
        result = self.manager.machine.export_image("non_existent_service")
        assert not result.is_success()


ExpectedDockerComponent = namedtuple(
    "ExpectedDockerComponent", ["name", "compose_file", "dockerfile", "group_name"]
)


class TestDockerComponentTypes:
    """
    Test that the DockerComposeFileManager correctly adds components with more
    unique file structure.
    """

    @pytest.fixture(autouse=True)
    def setup(self, constants: PathConstants) -> None:
        # Hardcode the expected results by manually checking sigray_base/compose.yml
        # The compose file is expected to be in the tmp folder while Dockerfile is
        # in the actual repo because:
        #   - When ComponentDependencyGraph tells YamlParser to create the nodes, it
        #       Uses constants.COMPONENTS_FOLDER to get the yml files, so the nodes'
        #       compose_file_path is in the temp folder.
        #   - The yml files define their paths with CIDER_REPO, so when DOckerComponent
        #       evaluates them, it uses the unchanged constants._cider_repo
        self.normal_component = ExpectedDockerComponent(
            "manta-align",
            constants.COMPONENTS_FOLDER / "manta/compose.yml",
            constants._cider_root / "components/manta/Dockerfile.Manta_IOC",
            "manta",
        )
        self.sigray_base_component = ExpectedDockerComponent(
            "ximea",
            constants.COMPONENTS_FOLDER / "sigray_base/compose.yml",
            constants._cider_root / "components/sigray_base/Dockerfile.ximea",
            "sigray_base",
        )
        self.aravis_component = ExpectedDockerComponent(
            "basler",
            constants.COMPONENTS_FOLDER / "sigray_base/compose.yml",
            constants._cider_root / "components/sigray_base/Dockerfile.aravis",
            "sigray_base",
        )
        self.sigray_base_and_aravis_component = ExpectedDockerComponent(
            "flir",
            constants.COMPONENTS_FOLDER / "sigray_base/compose.yml",
            constants._cider_root / "components/sigray_base/Dockerfile.aravis",
            "sigray_base",
        )
        self.normal_and_sigray_base_component = ExpectedDockerComponent(
            "medm",
            constants.COMPONENTS_FOLDER / "sigray_base/compose.yml",
            constants._cider_root / "components/sigray_base/Dockerfile.medm",
            "sigray_base",
        )
        self.all_components = {
            self.normal_component.name: self.normal_component,
            self.sigray_base_component.name: self.sigray_base_component,
            self.aravis_component.name: self.aravis_component,
            self.sigray_base_and_aravis_component.name: self.sigray_base_and_aravis_component,  # noqa
            self.normal_and_sigray_base_component.name: self.normal_and_sigray_base_component,  # noqa
        }

        config_io = ConfigIO(constants)
        script_runner = ScriptAdapter(config_io)
        self.docker_manager = OperateMachine(script_runner)
        machine_selector = NullMachineSelector(self.docker_manager)
        self.config_manager = MachineCreator(machine_selector)

        # Create the manager
        self.manager = DockerComposeFileManager(self.config_manager)

        create_temp_machine(test_machine, "mx-4127", self.config_manager)
        self.manager.select_machine(test_machine)

        for component in self.all_components.values():
            self.manager.add_component(component.name, component.group_name)

    def test_component_paths_are_correct(self):
        assert len(self.manager.current_components) > len(self.all_components)
        actual_components = {}
        expected_components = {}

        for actual_component in self.manager.current_components:
            if actual_component.name in self.all_components:
                expected_component = self.all_components[actual_component.name]
                actual_components[actual_component.name] = [
                    actual_component.compose_file,
                    actual_component.dockerfile,
                ]
                expected_components[expected_component.name] = [
                    expected_component.compose_file,
                    expected_component.dockerfile,
                ]
        assert actual_components == expected_components


class TestSigrayBasePaths:
    @pytest.fixture(autouse=True)
    def setup(self, constants):
        self.constants = PathConstants()
        config_io = ConfigIO(constants)
        self.script_runner = ScriptAdapter(config_io)

    def test_no_duplicate_sigray_base_dockers_exist(self) -> None:
        # Get a list of all sigray_base services
        sigray_base_compose_file = (
            self.constants.COMPONENTS_FOLDER / "sigray_base/compose.yml"
        )
        result = self.script_runner.load_compose_config([sigray_base_compose_file])
        yaml_result = yaml.safe_load(result)

        # Get a list of all services not in sigray_base
        sigray_base_services = set(yaml_result["services"].keys())

        # Find the intersection of the two sets (aka find all non-sigray_base services
        # that are defined in sigray_base)
        all_compose_files = set(self.constants.COMPONENTS_FOLDER.glob("**/compose.yml"))
        sigray_base_compose = set(
            self.constants.COMPONENTS_FOLDER.glob("**/sigray_base/compose.yml")
        )
        all_compose_files = all_compose_files - sigray_base_compose
        result = self.script_runner.load_compose_config(all_compose_files)
        all_yaml_result = yaml.safe_load(result)

        all_compose_files_services = set(all_yaml_result["services"].keys())

        non_sigray_base_services = sigray_base_services.intersection(
            all_compose_files_services
        )

        # Make sure the intersection is an empty set (no services exist that are
        # duplicates of sigray_base services)
        assert non_sigray_base_services == set()
