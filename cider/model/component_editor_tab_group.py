from typing import List

from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.docker_manager import PDockerManager
from cider.model.docker_component import DockerComponentModel


class ComponentEditorTabGroupModel:
    def __init__(
        self,
        component_list_manager: DockerComposeFileManager,
    ):
        self.component_list_manager = component_list_manager
        self.components = self.create_components()

    @property
    def names(self) -> List[str]:
        return [component.name for component in self.components]

    @property
    def docker_manager(self) -> PDockerManager:
        return self.component_list_manager.docker_manager

    def create_components(self) -> List[DockerComponentModel]:
        components = [
            DockerComponentModel(component)
            for component in self.component_list_manager.current_components
        ]
        components.sort(key=lambda x: x.name)
        return components

    def update_components(self) -> None:
        self.components = self.create_components()
