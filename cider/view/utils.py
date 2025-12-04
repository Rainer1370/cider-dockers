import inspect
from typing import Any, Callable

import qdarkstyle
from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtGui import QIcon, QPainter
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFormLayout,
    QGridLayout,
    QLayout,
    QScrollArea,
    QScrollBar,
    QStyledItemDelegate,
    QTextEdit,
    QWidget,
)

from cider.core.logger import set_up_logger


def make_layout(layout: QLayout, *args: QWidget) -> QLayout:
    """
    Adds widgets to a layout.
    :param layout: The layout to add the widgets to.
    :param args: The widgets to add to the layout.
    """
    if isinstance(layout, QFormLayout):
        for i in range(0, len(args), 2):
            if i + 1 < len(args):
                layout.addRow(args[i], args[i + 1])
            else:
                layout.addRow(args[i])
    else:
        for widget in args:
            layout.addWidget(widget)

    return layout


def clear_grid_layout(grid_layout: QGridLayout) -> None:
    """
    Clears a grid based on the count of the items in the grid.
    """
    count = grid_layout.count()
    # Go backwards to avoid indexing issues
    for i in reversed(range(count)):
        grid_layout.itemAt(i).widget().deleteLater()


def hide_layout(layout: QLayout) -> None:
    """
    Hides a layout by setting its visibility to False.
    :param layout: The layout to hide.
    """
    for i in range(layout.count()):
        item = layout.itemAt(i)
        if isinstance(item, QLayout):
            hide_layout(item)
        elif item.widget():
            item.widget().setVisible(False)


def show_layout(layout: QLayout) -> None:
    """
    Shows a layout by setting its visibility to True.
    :param layout: The layout to show.
    """
    for i in range(layout.count()):
        item = layout.itemAt(i)
        if isinstance(item, QLayout):
            show_layout(item)
        elif item.widget():
            item.widget().setVisible(True)


def setup_combobox(combobox: QComboBox) -> None:
    """
    Sets the combo boxes with the right styling and to display a scrollbar with it
    :param combobox: The combobox to style
    """
    combobox.view().setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    combobox.view().setAutoScroll(False)
    # Makes the list popup smaller, utilizing the scroll bar.
    combobox.setStyleSheet("combobox-popup: 0;")
    combobox.setItemDelegate(NoIconDelegate())


class NoIconDelegate(QStyledItemDelegate):
    """
    Delegate that removes the icon from the combobox. This is useful when the icon
    is not needed, as leaving it empty will still take up space.
    """

    def paint(self, painter: QPainter, option, index):
        option_without_icon = option
        option_without_icon.icon = QIcon()
        super().paint(painter, option_without_icon, index)


class ScrollAreaSyncer:
    """
    A class to sync scroll areas up together, meaning unified scrolling on all of them.
    """

    def __init__(self, *scroll_areas: QScrollArea | QTextEdit) -> None:
        self.scroll_areas = set(scroll_areas)

        for scroll_area in self.scroll_areas:
            scroll_area.verticalScrollBar().valueChanged.connect(
                lambda scroll_value, scroll=scroll_area: self._sync_scroll_bars(
                    scroll, scroll_value
                )
            )

        self.is_syncing = False

    @staticmethod
    def _get_scroll_bar(scroll_area: QScrollArea | QTextEdit) -> QScrollBar:
        """
        Gets the scroll bar from the scroll area.
        :param scroll_area: The scroll area to get the scroll bar from.
        :return: The scroll bar from the given scroll area.
        """
        return scroll_area.verticalScrollBar()

    def _sync_scroll_bars(
        self, scroll_area: QScrollArea | QTextEdit, scroll_value: int
    ) -> None:
        """
        Syncs the scroll areas together by calculating the proportional value for other
        scroll areas and setting them.
        :param scroll_area: The scroll area that is being modified.
        :param scroll_value: The scroll value of the modified scroll area.
        """
        if self.is_syncing:
            return

        self.is_syncing = True

        current_area_maximum = self._get_scroll_bar(scroll_area).maximum()
        proportion = scroll_value / current_area_maximum if current_area_maximum else 1

        areas_to_change = self.scroll_areas - {scroll_area}

        for area in areas_to_change:
            new_value = int(proportion * self._get_scroll_bar(area).maximum())
            area.verticalScrollBar().setValue(new_value)

        self.is_syncing = False

    def add_scroll_area(self, scroll_area: QScrollArea | QTextEdit) -> None:
        """
        Adds a scroll area to scroll areas set.
        :param scroll_area: The scroll area to add callbacks and add to the scroll area
         set.
        """
        scroll_area.verticalScrollBar().valueChanged.connect(
            lambda scroll_value, scroll=scroll_area: self._sync_scroll_bars(
                scroll, scroll_value
            )
        )
        self.scroll_areas.add(scroll_area)


def open_widget(widget_creator: Callable[[], Any]) -> None:
    """
    Open a widget in a new application.
    :param widget_creator: Function that creates the widget. It can include other logic,
    such as setting up the model and controller.
    """
    caller_name = get_caller_name()
    set_up_logger(caller_name)
    app = get_app()

    # Store the widget or controller to prevent it from being memory collected
    _ = widget_creator()
    app.exec()


def get_caller_name() -> str:
    """
    Get the name of the caller function.
    """
    frame = inspect.currentframe()
    caller_frame = frame.f_back.f_back
    caller_name = caller_frame.f_globals["__name__"]
    return caller_name


def get_app() -> QCoreApplication:
    """
    Create or get the current instance of the application.
    """
    app = QCoreApplication.instance()

    if app is None:
        app = QApplication([])

    if app.styleSheet() == "":
        app.setStyleSheet(qdarkstyle.load_stylesheet(qt_api="pyside6"))

    return app
