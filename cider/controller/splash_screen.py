from typing import Self

from cider.core.constants import PathConstants
from cider.model.splash_screen import SplashScreenModel
from cider.view.splash_screen import SplashScreenView


class SplashScreenController:
    @classmethod
    def create_controller(cls, model: SplashScreenModel) -> Self:
        """
        Creates a new instance of the SplashScreenController.
        :param model: The model for the splash screen.
        :return: The SplashScreenController.
        """
        view = SplashScreenView()
        controller = cls(model, view)
        return controller

    def __init__(self, model: SplashScreenModel, view: SplashScreenView):
        self.model = model
        self.view = view
        self.view.set_splashscreen(self.model.splash_screen_image)

    def show_splash_screen(self) -> None:
        """
        Shows the splash screen in the view.
        """
        self.view.show_splash_screen()

    def hide_splash_screen(self) -> None:
        """
        Hides the splash screen in the view.
        """
        self.view.hide_splash_screen()


def main():
    constants = PathConstants()
    view = SplashScreenView()
    model = SplashScreenModel(constants)
    controller = SplashScreenController(model, view)
    controller.show_splash_screen()
    return controller
