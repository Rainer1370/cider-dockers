import pytest

from cider.controller.main_window import MainWindowController
from cider.model.main_window import MainWindowModel
from cider.view.main_window import MainWindowView
from cider.view.utils import get_app


class TestMainWindowLoads:
    @pytest.fixture(autouse=True)
    def setup(self):
        self.app = get_app()

        self.model = MainWindowModel()
        self.view = MainWindowView()

        self.controller = MainWindowController(self.model, self.view)

    def test_window_loads(self):
        """
        Tests the window loads properly
        """
        self.controller.view.show()

        assert self.controller.view.isVisible()
