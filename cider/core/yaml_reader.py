import logging
import re
from pathlib import Path
from typing import Any, Callable, TextIO

import yaml

logger = logging.getLogger(__name__)


class TaggedScalarNode(yaml.ScalarNode):
    def __init__(self, tag: str, value: str):
        super().__init__(tag, value)
        self.value = value

    def __repr__(self):
        return f"{self.tag} {self.value}"


class IndentDumper(yaml.SafeDumper):
    def increase_indent(self, flow: bool = False, indentless: bool = False):
        return super().increase_indent(flow, False)


class YamlReader:
    def __init__(self):
        self.loader = self.get_loader()
        self.dumper = self.get_dumper()

    @staticmethod
    def reset_tag_constructor(
        loader: yaml.Loader, node: yaml.ScalarNode
    ) -> TaggedScalarNode:
        """
        A constructor for the !reset tag present in some of the docker compose files.
        :param loader: The loader to load the node with.
        :param node: The node to load.
        :return: The loaded node as a string.
        """
        return TaggedScalarNode("!reset", loader.construct_scalar(node))

    @staticmethod
    def reset_tag_representation(
        dumper: yaml.Dumper, data: TaggedScalarNode
    ) -> yaml.ScalarNode:
        """
        A representation for the !reset tag present in some of the docker compose files.
        :param dumper: The dumper to dump the data with.
        :param data: The data to dump.
        :return: The dumped data as a string.
        """
        return dumper.represent_scalar("!reset", data.value)

    @staticmethod
    def as_ordered_dict_representation(
        dumper: yaml.Dumper, data: dict[str, Any]
    ) -> yaml.MappingNode:
        """
        Dumps the dictionary in order.
        :param dumper: The dumper to dump the data with.
        :param data: The data to dump.
        :return: The mapping node of the dumped data.
        """
        return dumper.represent_dict(data.items())

    def get_loader(self) -> Callable[[TextIO], yaml.SafeLoader]:
        """
        Gets the loader for the YAML file, with the applied constructors.
        :return: A callable type to load the YAML file.
        """
        loader = yaml.SafeLoader
        loader.add_constructor("!reset", self.reset_tag_constructor)
        return loader

    def get_dumper(self) -> Callable[[TextIO], IndentDumper]:
        """
        Gets the dumper for the YAML file, with the applied representations.
        :return: A callable dumper to dump the YAML file.
        """
        dumper = IndentDumper

        dumper.add_representer(dict, self.as_ordered_dict_representation)
        dumper.add_representer(TaggedScalarNode, self.reset_tag_representation)

        return dumper

    def load(self, compose_file_path: Path) -> dict[str, Any]:
        """
        Load the YAML file
        :param compose_file_path: The file to load
        :return: A dictionary of the loaded YAML file
        """
        try:
            with open(compose_file_path, "r") as stream:
                loaded_content = yaml.load(stream, Loader=self.loader)  # nosec: B506
        except FileNotFoundError:
            logger.error(f"Compose File not found: {compose_file_path}")
            loaded_content = {}

        if not loaded_content:
            loaded_content = {}

        return loaded_content

    @staticmethod
    def _add_new_lines_before_service_names(
        service_names: list[str], yaml_output: str
    ) -> str:
        """
        Matches the whitespace before the service name only when there isn't a :\n
        before the line, this is done to so we to improve clarity of the services
        while not causing any invalid yaml files bad indentation which would be the
        case if we just added a new line before every service name.

        Example: cat: dog: cat dog: Here the first occurrence of dog won't be found
        as it has :\n before the whitespace before the word dog, the second
        occurrence of the word dog will be captured since cat doesn't have a ':'
        before it

        :param service_names: A list of service names
        :param yaml_output: The output from a yaml dump
        :return: A yaml compliant output that has new
         lines inbetween each service name
        """
        for name in service_names:
            service_name_line = re.search(
                rf"(?<!:\n)^\s+{name}:", yaml_output, re.MULTILINE
            )
            if service_name_line:
                service_name_line = service_name_line.group(0)
            else:
                continue
            yaml_output = re.sub(
                rf"(?<!:\n)^\s+{name}:",
                f"\n{service_name_line}",
                yaml_output,
                flags=re.MULTILINE,
            )
        return yaml_output

    def dump(self, data: dict[str, Any], destination_path: Path, **kwargs) -> None:
        """
        Dump the data to the stream.
        :param data: The data to dump.
        :param destination_path: The file to dump the data to.
        """
        services = data.get("services", {})

        yaml_output = yaml.dump(data, Dumper=self.dumper, **kwargs)
        formatted_output = self._add_new_lines_before_service_names(
            list(services.keys()), yaml_output
        )
        with open(destination_path, "w") as f:
            f.write(formatted_output)

    def loads(self, data: str) -> dict[str, Any]:
        """
        Load the data from a string.
        :param data: The data to load.
        :return: The loaded data as a string.
        """
        return yaml.load(data, Loader=self.loader)  # nosec: B506

    def dumps(self, data: dict[str, Any], **kwargs) -> str:
        """
        Dump the data to a string.
        :param data: The data to dump.
        :return: The dumped data as a string.
        """
        return yaml.dump(data, Dumper=self.dumper, **kwargs)
