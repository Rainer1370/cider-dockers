import logging
from typing import Dict, Set

from PySide6.QtCore import QStringListModel, Qt
from PySide6.QtGui import QStandardItem, QStandardItemModel

from cider.core.development_config import FeatureFlags
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.utils.event import Event

logger = logging.getLogger(__name__)


class ComponentListManagerModel:
    @staticmethod
    def create_checkable_item(name: str) -> QStandardItem:
        item = QStandardItem(name)
        item.setCheckable(True)
        return item

    def __init__(
        self,
        compose_context: DockerComposeFileManager,
        feature_flags: FeatureFlags,
    ):
        self.compose_context = compose_context
        self.feature_flags = feature_flags

        self.dependencies: Dict[str, QStandardItem] = {}
        self.items = {}
        self.is_edit_mode = False

        self.update_existing_machines = Event()
        self.config_context.settings_updated_event.subscribe(
            self.update_existing_machines.notify
        )

        # Models
        self.existing_machines = QStringListModel(self.config_context.existing_machines)
        self.tree_model: QStandardItemModel | None = None
        self.view_tree_model = QStandardItemModel()
        self.update_view_tree_model()

    @property
    def config_context(self) -> MachineCreator:
        return self.compose_context.config_manager

    @property
    def current_machine(self) -> str:
        return self.config_context.serial_number

    @property
    def current_component_names(self) -> Set[str]:
        return {
            component.unique_service_name
            for component in self.compose_context.current_components
        }

    @property
    def components_change_started_event(self) -> Event:
        return self.compose_context.components_change_started_event

    @property
    def components_change_finished_event(self) -> Event:
        return self.compose_context.components_change_finished_event

    def update_machines_from_context(self) -> None:
        """
        Updates the list of existing machines in the dropdown from the context.
        """
        self.existing_machines.setStringList(self.config_context.existing_machines)

    def create_tree_model(self) -> None:
        """
        Create the tree model of the components organized by group, service,
        and dependencies.
        :return: Tree model
        """
        model = QStandardItemModel()

        # Get all components and add them to the model as a main component
        for group_name, group_dict in self.compose_context.group_dict.items():
            # We don't want the user to be able to add dependency components
            # on their own. They should only be added with actual components
            if (
                group_name
                in self.compose_context.groups_with_only_dependency_components
            ):
                continue

            group_item = QStandardItem(group_name)
            model.appendRow(group_item)

            for service_name, dependencies in group_dict.items():
                component_item = self.create_checkable_item(service_name)
                self.items[service_name] = component_item
                group_item.appendRow(component_item)

                for dependency_name in dependencies:
                    dep_item = self.create_checkable_item(dependency_name)
                    dep_item.setEnabled(False)
                    component_item.appendRow(dep_item)
                    self.dependencies[dependency_name] = dep_item

        # Hide base dockers from the tree view
        self.tree_model = model

    def update_view_tree_model(self) -> None:
        """
        Clear the view tree model and create a new tree containing the component names
        that are not dependencies. Each component will contain its dependencies.
        :return:
        """
        self.view_tree_model.clear()
        for name in self.current_component_names:
            item = QStandardItem(name)
            self.view_tree_model.appendRow(item)

    def load_machine_settings(self, serial_number: str) -> None:
        self.compose_context.select_machine(serial_number)
        self.check_current_components()
        self.update_view_tree_model()

    def check_current_components(self) -> None:
        self.tree_model.blockSignals(True)
        self.uncheck_all_items()
        self.check_items(self.current_component_names)
        self.tree_model.blockSignals(False)

    def uncheck_all_items(self, parent_item: QStandardItem | None = None) -> None:
        if parent_item is None:
            parent_item = self.tree_model.invisibleRootItem()

        # Iterate over all children of the parent item
        for row in range(parent_item.rowCount()):
            item = parent_item.child(row)

            # Only check dependencies to show that they will be included
            # (disable after to prevent users from checking it)
            if item.text() in self.dependencies:
                item.setCheckable(True)

            # Uncheck the item
            if parent_item is not self.tree_model.invisibleRootItem():
                item.setCheckState(Qt.Unchecked)

            # Don't allow user to check it now
            if item.text() in self.dependencies:
                item.setCheckable(False)

            # Recursively uncheck all children of the item
            self.uncheck_all_items(item)

    def check_items(
        self, items_to_check: Set[str], parent_item: QStandardItem | None = None
    ):
        if parent_item is None:
            parent_item = self.tree_model.invisibleRootItem()

        # Iterate over all children of the parent item
        for row in range(parent_item.rowCount()):
            item = parent_item.child(row)

            if item.text() in self.dependencies:
                item.setCheckable(True)

            is_group_folder = parent_item is self.tree_model.invisibleRootItem()

            if item.text() in items_to_check and not is_group_folder:
                item.setCheckState(Qt.Checked)

            if item.text() in self.dependencies:
                item.setCheckable(False)

            # Recursively check all children of the item
            self.check_items(items_to_check, item)

    def update_machine_components(self, item: QStandardItem) -> None:
        """
        Add or remove components from the machine based on its check state and
        updates the machine's compose file.
        """
        service_name = item.text()
        serial_number = self.compose_context.config_manager.serial_number

        # Parent should be a group label
        parent_item = item.parent()
        assert parent_item is not None
        group_name = parent_item.text()

        if item.checkState() == Qt.Checked:
            logger.info(
                f"User is adding {service_name} from {group_name} to the "
                f"machine {serial_number}"
            )
            self.compose_context.add_component(service_name, group_name)
        else:
            logger.info(
                f"User is removing {service_name} from the machine {serial_number}"
            )
            self.compose_context.remove_component(
                service_name, is_unique_service_name=True
            )
