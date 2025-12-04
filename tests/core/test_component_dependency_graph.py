from collections import defaultdict

import pytest

from cider.core.component_dependency_graph import ComponentDependencyGraph
from cider.core.config_io import ConfigIO
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector

test_machine = "test"


class TestComponentDependencyGraph:
    @pytest.fixture(autouse=True)
    def setup(self, constants):
        config_io = ConfigIO(constants)
        script_runner = ScriptAdapter(config_io)

        self.docker_manager = OperateMachine(script_runner)
        machine_selector = MachineSelector(self.docker_manager)

        self.config_manager = MachineCreator(machine_selector)
        self.manager = ComponentDependencyGraph(
            self.config_manager, self.docker_manager
        )

    def test_all_compose_files_are_found(self):
        # Make the test easier to write by testing the parent folders instead of
        # checking all their full paths
        expected_parent_folders = {
            "andor",
            "apx1",
            "aravis",
            "archiver",
            "epics",
            "excillum",
            "imagej",
            "labjack",
            "manta",
            "mcdaq",
            "medm",
            "meer",
            "pxm1",
            "qd",
            "qd_calibrate",
            "shadobox",
            "sigray_base",
            "spinview",
            "tucsen",
            "xrf1",
        }
        parent_folders = self.manager.get_group_names()
        assert parent_folders.symmetric_difference(expected_parent_folders) == set()

    def test_all_dockers_are_found(self):
        expected_dockers = {
            "andor-base",
            "andor-gen1",
            "andor-gen2",
            "andor-cmos",
            "apx1",
            "apx1-base",
            "apx1-apex-1519",
            "aravis-base",
            "aravis-base-ubuntu-22",
            "photonic",
            "ximea",
            "basler",
            "basler2",
            "flir",
            "flir-spinnaker",
            "archiver",
            "epics",
            "excillum",
            "imagej",
            "labjack-base",
            "labjack",
            "manta-base",
            "manta-align",
            "manta-safety",
            "mcdaq",
            "medm",
            "meer",
            "meer-tcp",
            "meer-usb",
            "pxm1-base",
            "pxm1-chroma",
            "pxm1-gen1",
            "pxm1-gen2",
            "pxm1-gen2-iocs",
            "pxm1-merck-stage",
            "pxm1-manch",
            "pxm1-talbot",
            "qd",
            "qd-calibrate",
            "shadobox",
            "sigray-base",
            "sigray-iocs",
            "spinview",
            "tucsen",
            "xrf1-base",
            "xrf1-attomap-200",
            "xrf1-attomap-310",
        }
        all_dockers = self.manager.get_component_names()
        assert all_dockers.symmetric_difference(expected_dockers) == set()

    def test_allowed_dockers_are_correct(self):
        expected_dockers = {  # noqa
            "andor-gen1",
            "andor-gen2",
            "andor-cmos",
            "apx1",
            "photonic",
            "ximea",
            "basler",
            "basler2",
            "flir-spinnaker",
            "archiver",
            "imagej",
            "labjack",
            "manta-align",
            "manta-safety",
            "medm",
            "meer-tcp",
            "meer-usb",
            "pxm1-gen1",
            "pxm1-gen2",
            "pxm1-gen2-iocs",
            "pxm1-manch",
            "pxm1-talbot",
            "qd",
            "qd-calibrate",
            "shadobox",
            "spinvew",
            "tucsen",
            "xrf1-attomap-200",
        }

    def test_ignored_dockers_are_correct(self):
        ...

    def test_dependencies_are_marked_correctly(self):
        expected_dockers = {
            "andor-base",
            "apx1-base",
            "aravis-base",
            "aravis-base-ubuntu-22",
            "manta-base",
            "pxm1-base",
            "sigray-base",
            "xrf1-base",
        }
        not_dependency = set()
        for service_name in expected_dockers:
            node = self.manager.get_component_node(service_name)
            if not node.is_dependency:
                not_dependency.add(node.service_name)

        assert (
            not_dependency == set()
        ), f"These dockers are not marked as dependencies: {not_dependency}"

    def test_get_dependencies_from_yml_returns_nothing_if_there_are_no_dependencies(
        self,
    ):
        expected_dependencies = set()
        node = self.manager.get_component_node("sigray-base")
        assert node.dependencies == expected_dependencies

    def test_dependencies_from_yml_are_correct_for_services_with_the_same_name_but_different_groups(  # noqa
        self,
    ):
        node_with_no_dependencies = self.manager.get_component_node("meer", "meer")
        assert (
            self.manager.get_dependency_nodes(node_with_no_dependencies.service_name)
            == set()
        )

        node_with_dependencies = self.manager.get_component_node("medm", "sigray_base")
        assert (
            self.manager.get_dependency_nodes(node_with_dependencies.service_name)
            != set()
        )

    def test_dependencies_that_are_only_defined_in_common_services_are_included(self):
        service_name = "manta-align"
        group_name = "manta"
        dependency_nodes = self.manager.get_dependency_nodes(service_name, group_name)
        expected_names = {"manta-base"}
        actual_names = {node.service_name for node in dependency_nodes}
        assert expected_names == actual_names

    def test_dependencies_that_come_from_both_sigray_base_nor_common_dependencies_are_included(  # noqa
        self,
    ):
        service_name = "pxm1-gen2-iocs"
        dependency_nodes = self.manager.get_dependency_nodes(service_name)
        expected_names = {"pxm1-base", "sigray-iocs"}
        actual_names = {node.service_name for node in dependency_nodes}
        assert expected_names == actual_names

    def test_dependencies_are_correct_for_services_with_aravis_and_sigray_base_groups(
        self,
    ):
        service_name = "ximea"
        group_names = self.manager.component_dict[service_name].keys()
        assert "aravis" in group_names
        assert "sigray_base" in group_names

        dependencies = {
            "aravis": {"aravis-base"},
            "sigray_base": {"sigray-base", "sigray-iocs"},
        }

        for group_name in group_names:
            node = self.manager.get_component_node(service_name, group_name)
            expected_dependencies = dependencies[group_name]
            assert node.dependencies == expected_dependencies

    def test_standard_container_names_match_auto_save_folders(self):
        """
        Assert that the standard container name is in the autosave path.
        """
        for dict_node in self.manager.component_dict.values():
            # Loop through the dict of containers with the same service name
            for container in dict_node.values():
                node = self.manager.get_component_node(
                    container.service_name, container.group_name
                )
                if node.service_name == "manta-align":
                    continue

                if not node.local_autosave_folders:
                    continue

                has_valid_autosave_path = False

                for autosave_path in node.local_autosave_folders:
                    path_parts = autosave_path.parts
                    for i, part in enumerate(path_parts):
                        if i > 0 and path_parts[i - 1].startswith(
                            node.standard_container_name
                        ):
                            has_valid_autosave_path = True
                            break

                    if has_valid_autosave_path:
                        break

                # Check if there is an autosave path in the container common dockers
                # which are templates don't have autosave paths
                assert has_valid_autosave_path

    def test_all_environment_variables_have_default_values(self) -> None:
        """
        This avoids the docker compose warning about unset variables spamming our log.

        Example:
            WARN[0000] The "FLIR1_SERIAL" variable is not set. Defaulting to a blank
            string.
        """
        variables_to_ignore = {"CAMERA_ID", "DISPLAY", "FQ_HOSTNAME"}

        # Get all environment variables used by existing nodes
        env_vars_to_service_name = defaultdict(set)
        for service_name, component_group in self.manager.component_dict.items():
            for group_name, component in component_group.items():
                # Only care about the unresolved variables, since that means
                #  they were unset
                for key, value in component.environment.items():
                    if value == "" and key not in variables_to_ignore:
                        env_vars_to_service_name[key].add(service_name)

        # Get the variables with default values in Docker_env.list
        default_variables = set(self.config_manager.common_settings.keys())

        # Find variables that are used but have no default value
        missing_defaults = set(env_vars_to_service_name) - default_variables
        missing_defaults_map = {
            key: env_vars_to_service_name[key] for key in missing_defaults
        }

        assert (
            not missing_defaults
        ), f"Unset environment variables without defaults: {missing_defaults_map}"

    def test_abstract_services_are_not_in_the_graph(self) -> None:
        abstract_service = ("common-base-container", "sigray_base")
        node = self.manager.get_component_node(*abstract_service)
        assert (
            node is None
        ), f"Abstract service {abstract_service} should not be in the graph."

    def test_update_node_creates_a_new_node(self) -> None:
        node = self.manager.get_component_node("pxm1", "sigray_base")
        node_id = id(node)
        self.manager.update_node(node.service_name, node.group_name)

        new_node = self.manager.get_component_node(node.service_name, node.group_name)
        new_node_id = id(new_node)

        assert new_node is not None
        assert node_id != new_node_id

    def test_updating_an_abstract_node_does_nothing(self) -> None:
        abstract_service = ("common-base-container", "sigray_base")
        node = self.manager.get_component_node(*abstract_service)
        assert node is None

        new_node = self.manager.update_node(*abstract_service)
        assert new_node is None
