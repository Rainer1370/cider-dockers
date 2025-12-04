import logging

from cider.core.constants import PathConstants
from cider.model.version import VersionModel
from cider.view.utils import open_widget
from cider.view.version import VersionView

logger = logging.getLogger(__name__)


class VersionController:
    def __init__(self, model: VersionModel, view: VersionView) -> None:
        self.model = model
        self.view = view

        self.set_version()
        self.set_background()
        self.view.set_copyright(self.model.copyright_text)

        self.set_callbacks()

    def set_callbacks(self) -> None:
        self.view.on_version_number_clicked(self.copy_version_to_clipboard)

    def set_background(self) -> None:
        """
        Sets the background from the model to the view.
        """
        self.view.set_background(self.model.logo_path)

    def set_version(self) -> None:
        """
        Sets the version from the model to the view.
        """
        self.view.set_version(self.model.version)

    def copy_version_to_clipboard(self) -> None:
        """
        Copies the version number to the clipboard.
        """
        logger.info("Version number copied to clipboard")
        self.view.copy_version()


def main() -> VersionController:
    constants = PathConstants()
    model = VersionModel(constants)
    view = VersionView()

    controller = VersionController(model, view)
    controller.view.show()

    return controller


if __name__ == "__main__":
    open_widget(main)
