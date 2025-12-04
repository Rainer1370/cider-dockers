import logging
import traceback

from PySide6.QtCore import QThreadPool

from cider.controller.main_window import MainWindowController
from cider.controller.splash_screen import SplashScreenController
from cider.core.constants import PathConstants
from cider.core.worker import Worker
from cider.model.main_window import MainWindowModel
from cider.model.splash_screen import SplashScreenModel
from cider.view.main_window import MainWindowView
from cider.view.utils import get_app

logger = logging.getLogger(__name__)


class MainWindowHandler:
    def __init__(self):
        self.constants = PathConstants()
        self.app = get_app()

        self.splash_screen_model = SplashScreenModel(self.constants)
        self.splash_screen_controller = SplashScreenController.create_controller(
            self.splash_screen_model
        )

        self.load_splash_screen()

        self.main_window_view = MainWindowView()
        self.main_window_model: MainWindowModel | None = None
        self.main_window_controller: MainWindowController | None = None

        self.thread_pool = QThreadPool()
        self.load_model()

        self.run_app()

    def load_model(self) -> None:
        """
        Loads the model in a thread to stop the splash screen from hanging while making
        the model
        """
        worker = Worker(self.make_main_window_model)
        worker.signals.result.connect(self.load_main_window)
        self.thread_pool.start(worker)

    @staticmethod
    def make_main_window_model() -> MainWindowModel:
        """
        Makes the main window model.
        :return: The main windows model to be put into a controller.
        """
        main_model = MainWindowModel()
        return main_model

    def load_main_window(self, model: MainWindowModel) -> None:
        """
        Makes the controller with the given the model and hides the splash screen from
        the view and shows the main windows view.
        :param model: The model of the main window that was made from the thread
        """
        self.main_window_model = model
        self.main_window_controller = MainWindowController(
            self.main_window_model, self.main_window_view
        )
        self.splash_screen_controller.hide_splash_screen()
        self.main_window_controller.view.show()

    def load_splash_screen(self) -> None:
        """
        Shows the splash screen and processes the queued events so the splash screen
        is fully rendered otherwise a blank splash screen will show up instead of the
        rendered image.
        """
        self.splash_screen_controller.show_splash_screen()
        self.app.processEvents()

    def run_app(self) -> None:
        """
        Runs the QT application main loop.
        """
        self.app.exec()


if __name__ == "__main__":
    try:
        MainWindowHandler()
    except Exception as e:
        logger.error(e)
        traceback.print_exc()
