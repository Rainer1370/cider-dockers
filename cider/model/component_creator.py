from cider.core.component_creator import ComponentCreator


class ComponentCreatorModel:
    def __init__(self, context: ComponentCreator) -> None:
        self.context = context

    @property
    def name(self) -> str:
        return self.context.component.name

    @name.setter
    def name(self, value: str) -> None:
        self.context.component.name = value

    @property
    def boot_path(self) -> str:
        return self.context.component.ioc_boot_path

    @boot_path.setter
    def boot_path(self, value: str) -> None:
        self.context.component.ioc_boot_path = value

    @property
    def can_create(self) -> bool:
        return self.context.can_create

    def create(self) -> None:
        self.context.create()

    def remove(self) -> None:
        self.context.remove()
