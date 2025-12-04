from typing import List

from PySide6.QtWidgets import QTabWidget, QWidget

from cider.view.docker_component import DockerComponentView


class ComponentEditorTabGroupView(QTabWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.tabs = []

    def create_tabs(self, tab_names: List[str]) -> None:
        self.clear()
        self.tabs = []

        for tab_name in tab_names:
            tab = DockerComponentView()
            self.tabs.append(tab)
            self.addTab(tab, tab_name)
