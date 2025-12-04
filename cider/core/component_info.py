from abc import ABC
from dataclasses import InitVar, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ComponentInfo(ABC):
    """
    The base class for all component info classes. This class is not meant to be made
    directly. Contains a basic reflection of a docker service's data in a compose file.
    Generally, the compose file will come from the components folder. Any variables
    will remain unevaluated.
    """

    service_name: str
    compose_file_path: Path
    raw_config: InitVar[dict[str, Any]]

    tty: str | None = field(init=False)
    stdin_open: str | None = field(init=False)

    container_name: str = field(init=False)

    image: str = field(init=False)
    extends: dict[str, Any] | str | None = field(init=False)

    args: dict[str, Any] = field(init=False)
    context: str = field(init=False)
    additional_contexts: dict[str, str] = field(init=False)
    dockerfile: str = field(init=False)
    environment: dict[str, str] = field(init=False)
    ports: list[str] = field(init=False)
    volumes: list[str] = field(init=False)
    command: list[str] | str = field(init=False)
    depends_on: dict[str, dict[str, Any]] | str | list[str] | None = field(init=False)

    @property
    def raw_config(self) -> dict[str, Any]:
        config_dict = {
            "container_name": self.container_name,
            "tty": self.tty,
            "stdin_open": self.stdin_open,
            "image": self.image,
            "extends": self.extends,
            "build": {
                "args": self.args,
                "context": self.context,
                "additional_contexts": self.additional_contexts,
                "dockerfile": self.dockerfile,
            },
            "environment": self.environment,
            "ports": self.ports,
            "volumes": self.volumes,
            "command": self.command,
            "depends_on": self.depends_on,
        }
        self.recursive_remove_empty_keys(config_dict)

        return config_dict

    def __post_init__(self, raw_config: dict[str, Any]) -> None:
        """
        Post-initialization method to set the default values for the fields that are
        not initialized in the constructor.
        """
        if self.service_name is not None:
            raw_config = raw_config.get(self.service_name, raw_config)

        self.tty = raw_config.get("tty", None)
        self.stdin_open = raw_config.get("stdin_open", None)
        self.container_name = raw_config.get("container_name", "")
        self.image = raw_config.get("image", "")
        self.extends = raw_config.get("extends", None)

        build_context = raw_config.get("build", {})
        self.args = build_context.get("args", {})
        self.context = build_context.get("context", "")
        self.additional_contexts = build_context.get("additional_contexts", {})
        self.dockerfile = build_context.get("dockerfile", "")

        self.environment = raw_config.get("environment", {})
        self.ports = raw_config.get("ports", [])
        self.volumes = raw_config.get("volumes", [])
        self.command = raw_config.get("command", [])
        self.depends_on = raw_config.get("depends_on", None)

    def __hash__(self) -> int:
        """
        Returns the hash of the service name.
        :return: The hash of the service name.
        """
        return hash(id(self))

    @property
    def group_name(self) -> str:
        return self.compose_file_path.parent.name

    @classmethod
    def get_extended_service_and_file(
        cls, extends_dict: str | dict[str, str | dict], compose_path: Path
    ) -> tuple[Path | None, str | None]:
        """
        Get the service name and compose file path from this service's extends key.
        :param extends_dict: The "extends" dictionary in the service's compose file.
        :param compose_path: Compose file path to the service who has this
            extends dict.
        :return: The service name and compose file of the extended service
        """
        extends_dict = cls.format_extension_config(extends_dict, compose_path)
        extension_name = extends_dict.get("service")
        extension_file = extends_dict.get("file")

        if extension_file is not None:
            extension_file = Path(extension_file)

        return extension_file, extension_name

    @staticmethod
    def format_extension_config(
        extends_dict: str | dict[str, Any], compose_path: Path
    ) -> dict[str, Any]:
        """
        Formats the extends dictionary to use service and file keys instead of
        just the service name.
        :param compose_path: Path to this component's compose file.
        :param extends_dict: This component's extends dictionary from its compose file.
        """
        if isinstance(extends_dict, dict):
            extension_file = extends_dict.get("file")
            extension_name = extends_dict.get("service")

            if not extension_file:
                extension_file = compose_path
        else:
            extension_file = compose_path
            extension_name = extends_dict

        config = {"service": extension_name, "file": extension_file}
        return config

    def get_extended_services(self) -> set[str]:
        """
        Get all depths of extended services for this component.

        For example, if pxm1-gen2-iocs extends pxm1-gen2, which extends pxm1-common,
        this will return {"pxm1-gen2", "pxm1-common"}.
        :return: Set of all extended services for this component.
        """
        extends = self.extends
        extended_services = set()
        while extends:
            _, service = self.get_extended_service_and_file(
                extends, self.compose_file_path
            )
            extended_services.add(service)
            extends = extends.get("extends")

        return extended_services

    def recursive_remove_empty_keys(self, compose_dictionary: dict[str, Any]) -> None:
        """
        Recursively removes empty keys from the given dictionary. This is useful to
        ensure that the configuration does not contain any empty keys or values.
        :param compose_dictionary: The dictionary to remove empty keys from.
        :return: The updated dictionary with empty keys removed.
        """
        for key in list(compose_dictionary.keys()):
            item = compose_dictionary[key]
            if isinstance(item, dict):
                self.recursive_remove_empty_keys(item)
                if not compose_dictionary[key]:
                    del compose_dictionary[key]
            else:
                if not item:
                    del compose_dictionary[key]

    def dictionary_to_string(
        self, dictionary: dict[str, Any], indent_amount: int = 2
    ) -> str:
        """
        Converts a dictionary to a string representation.
        :param dictionary: The dictionary to convert.
        :param indent_amount: The amount of indentation to use for nested dictionaries.
        :return: A string representation of the dictionary.
        """
        indent = " " * indent_amount
        message = "\n"

        for key, item in dictionary.items():
            if isinstance(item, dict):
                new_indent = indent_amount + 2
                new_dictionary = self.dictionary_to_string(
                    item, indent_amount=new_indent
                )

                message += f"{indent}{key}: {new_dictionary}\n"
            else:
                message += f"{indent}{key}: {repr(item)}\n"

        return message.rstrip()

    def __str__(self) -> str:
        """
        Creates the string representation of component info.
        :return: The string representation of component info.
        """
        return self.dictionary_to_string({self.service_name: self.raw_config})

    def __repr__(self):
        class_name = self.__class__.__name__
        return f"{class_name}({self.service_name}, {self.group_name})"
