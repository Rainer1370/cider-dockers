import pytest

from cider.core.component_creator import ComponentCreationData
from cider.core.config_io import ConfigIO
from cider.core.constants import PathConstants
from cider.core.yaml_parser import YamlParser
from cider.core.yml_docker_component import YmlDockerComponent


class TestYamlParser:
    example_service = "test-service"

    def setup(self) -> None:
        config_io = ConfigIO()
        self.yaml_parser = YamlParser(config_io)

        service_with_two_layers_of_extensions = "pxm1-gen2-iocs"
        self.component_with_two_layers_of_extensions = (
            self.yaml_parser.get_yaml_component(
                service_with_two_layers_of_extensions, "pxm1"
            )
        )

        component_path_data = ComponentCreationData("test", self.constants, "")
        self.sigray_base_compose_file = component_path_data.sigray_base_compose_file

    @property
    def constants(self) -> PathConstants:
        return self.yaml_parser.constants

    @pytest.mark.parametrize(
        "compose_dict",
        [
            depends_on_with_service_in_key := {example_service: {}},
            depends_on_with_service_in_list := [example_service],
            extends_with_service_as_str := example_service,
            extends_with_service_key := {"service": example_service},
        ],
    )
    def test_compose_dict_converts_to_set_correctly(
        self, compose_dict: dict | str | list
    ) -> None:
        actual_services = YmlDockerComponent.convert_extends_and_depends_on_dict_to_set(
            compose_dict
        )
        expected_services = {self.example_service}
        assert actual_services == expected_services

    def test_yaml_parser_gets_all_extensions(self) -> None:
        expected_extended_services = {"pxm1-gen2", "pxm1-common"}
        assert (
            self.component_with_two_layers_of_extensions.extended_services
            == expected_extended_services
        )

    def test_component_gets_extended_environment_variables(self) -> None:
        """
        Check that a component has all the environment variables defined in its
        extensions, and that they have the same values.
        """
        extended_services = (
            self.component_with_two_layers_of_extensions.extended_services
        )
        variables_with_wrong_values = {}

        for service in extended_services:
            component = self.yaml_parser.get_yaml_component(service, "pxm1")

            for variable, value in component.environment:
                if (
                    variable
                    not in self.component_with_two_layers_of_extensions.environment
                    or variable
                    not in self.component_with_two_layers_of_extensions.extends
                ):
                    variables_with_wrong_values[variable] = value

        assert not variables_with_wrong_values

    def test_component_has_all_dependencies(self) -> None:
        sigray_base_service = "ximea"
        component = self.yaml_parser.get_yaml_component(
            sigray_base_service, self.sigray_base_compose_file
        )

        expected_dependencies = {"sigray-base"}
        actual_dependencies = component.dependencies
        assert actual_dependencies.symmetric_difference(expected_dependencies) == set()

    def test_component_autosave_folders_are_correct(self) -> None:
        component = self.yaml_parser.get_yaml_component(
            "mcdaq", self.sigray_base_compose_file
        )

        expected_autosave_folders = {
            self.constants.IOC_DATA / "mcdaq-e1608/autosave",
            self.constants.IOC_DATA / "mcdaq-etc/autosave",
        }
        assert component.local_autosave_folders == expected_autosave_folders

    def test_component_log_folders_are_correct(self) -> None:
        component = self.yaml_parser.get_yaml_component(
            "mcdaq", self.sigray_base_compose_file
        )

        expected_log_folders = {
            self.constants.IOC_DATA / "mcdaq-e1608/iocInfo",
            self.constants.IOC_DATA / "mcdaq-etc/iocInfo",
        }
        assert component.local_log_folders == expected_log_folders
