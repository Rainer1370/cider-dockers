import logging

from cider.core.component_creator import ComponentCreationData, ComponentCreator
from cider.core.config_io import ConfigIO
from cider.core.constants import PathConstants
from cider.model.component_creator import ComponentCreatorModel
from cider.view.component_creator import ComponentCreatorView
from cider.view.utils import open_widget

logger = logging.getLogger(__name__)


class ComponentCreatorController:
    def __init__(
        self, model: ComponentCreatorModel, view: ComponentCreatorView
    ) -> None:
        self.model = model
        self.view = view

        self.view.set_name(self.model.name)
        self.view.set_boot_path(self.model.boot_path)
        self.set_enable_for_create_button()
        self.set_callbacks()

    def set_callbacks(self) -> None:
        self.view.on_name_changed(self.on_name_changed)
        self.view.on_boot_path_changed(self.on_boot_path_changed)
        self.view.on_create_clicked(self.on_create_clicked)
        self.view.on_remove_clicked(self.on_remove_clicked)

    def on_name_changed(self, name: str) -> None:
        """
        Update the name of the component.
        :param name: Name of the component
        """
        logger.info(f"Set name to {name}")
        self.model.name = name
        self.set_enable_for_create_button()

    def on_boot_path_changed(self, boot_path: str) -> None:
        """
        Update the boot path of the component.
        :param boot_path: Parent folder of the IOC's boot file.
        """
        logger.info(f"Set boot path to {boot_path}")
        self.model.boot_path = boot_path
        self.set_enable_for_create_button()

    def on_create_clicked(self) -> None:
        """
        Create the component.
        """
        logger.info("User clicked create")
        self.model.create()

    def on_remove_clicked(self) -> None:
        """
        Remove the component.
        """
        logger.info("User clicked remove")
        self.model.remove()

    def set_enable_for_create_button(self) -> None:
        """
        Enable or disable the create button.
        """
        self.view.set_enable_for_create_button(self.model.can_create)


def main() -> ComponentCreatorController:
    """
    Main function to run the component creator controller.
    """
    # Create the model and view
    constants = PathConstants()
    config_io = ConfigIO(constants)
    component = ComponentCreationData("test", constants, "test")
    context = ComponentCreator(component, config_io)
    test_model = ComponentCreatorModel(context)
    test_view = ComponentCreatorView()

    # Create the controller
    controller = ComponentCreatorController(test_model, test_view)

    # Show the view
    test_view.show()
    return controller


if __name__ == "__main__":
    open_widget(main)
