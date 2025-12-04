from PySide6.QtWidgets import QLayout


def clear_layout(layout: QLayout) -> None:
    """
    Remove all items (widgets and sub-layouts) from the layout.

    :param layout: Layout we want to clear
    """
    while layout.count() > 0:
        child = layout.takeAt(0)
        w = child.widget()

        if w is not None:
            w.deleteLater()
        elif child.spacerItem():
            layout.removeItem(child)
        else:
            # Clear the child's sub-layouts
            clear_layout(child.layout())
