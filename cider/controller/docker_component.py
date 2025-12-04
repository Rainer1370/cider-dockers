import logging

from PySide6.QtCore import QModelIndex, QThreadPool

from cider.core.config_io import ConfigIO
from cider.core.docker_component import DockerComponent
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.core.worker import Worker
from cider.model.docker_component import DockerComponentModel
from cider.model.fileModel import FileTreeLabels
from cider.view.docker_component import DockerComponentView
from cider.view.utils import open_widget

logger = logging.getLogger(__name__)


class DockerComponentController:
    """
    Controller for the :class:`DockerComponent` MVC classes.

    It adds the ability to:
    - Open files and folders with the OS's default application when buttons are clicked
    - Set up two-way data binding between the model and view for the build and run
        file trees
    """

    def __init__(self, model: DockerComponentModel, view: DockerComponentView) -> None:
        self.model = model
        self.view = view

        self.view.set_metadata(self.model.name, self.model.metadata)
        self.view.set_additional_contexts(self.model.additional_contexts)
        self.view.set_environment_variables(self.model.environment_variables)
        self.view.set_build_tree_model(
            self.model,
            [
                FileTreeLabels.NAME.value,
                FileTreeLabels.LOCAL_PATH.value,
                FileTreeLabels.SIZE.value,
                FileTreeLabels.TYPE.value,
                FileTreeLabels.DATE_MODIFIED.value,
            ],
        )

        self.view.add_bind_mounts_to_run_tree(
            self.model.bind_mounts,
            [
                FileTreeLabels.NAME.value,
                FileTreeLabels.LOCAL_PATH.value,
                FileTreeLabels.DOCKER_PATH.value,
            ],
            model.file_path_role,
        )

        self.thread_pool = QThreadPool()
        self.set_callbacks()

    # Callbacks
    def set_callbacks(self) -> None:
        self.view.on_compose_file_clicked(self.open_compose_file)
        self.view.on_common_compose_file_clicked(self.open_common_compose_file)
        self.view.on_dockerfile_clicked(self.open_dockerfile)
        self.view.on_build_folder_clicked(self.open_build_folder)
        self.view.on_startup_service_file_clicked(self.open_startup_service_file)
        self.view.on_additional_context_folder_clicked(
            self.open_additional_context_folder
        )
        self.view.env_var_changed.connect(self.env_var_changed)

        self.view.on_build_tree_item_double_clicked(self.open_build_file)
        self.view.on_run_tree_item_double_clicked(self.open_run_file)

        self.view.on_build_button_clicked(self.rebuild_docker_image)
        self.view.on_recreate_button_clicked(self.recreate_docker_container)

    def open_compose_file(self) -> None:
        self.model.open_file(self.model.compose_file)

    def open_common_compose_file(self) -> None:
        self.model.open_file(self.model.common_compose_file)

    def open_dockerfile(self) -> None:
        self.model.open_file(self.model.dockerfile)

    def open_build_folder(self) -> None:
        self.model.open_file(self.model.build_context)

    def open_startup_service_file(self) -> None:
        self.model.open_file(self.model.startup_service_file)

    # Methods
    def open_build_file(self, model_index: QModelIndex) -> None:
        file_path = str(self.model.get_file_path_from_model_index(model_index))
        self.model.open_file(file_path)

    def open_run_file(self, model_index: QModelIndex) -> None:
        file_path = str(
            self.model.get_file_path_from_multi_file_model_index(model_index)
        )
        self.model.open_file(file_path)

    def open_additional_context_folder(self, key: str) -> None:
        file_path = self.model.additional_contexts[key]
        self.model.open_file(file_path)

    def rebuild_docker_image(self) -> None:
        logger.info(f"User clicked the rebuild button for {self.model.name}")
        self.view.start_progress_bar()

        worker = Worker(self.model.rebuild_docker_image)
        worker.signals.finished.connect(self.view.stop_progress_bar)
        self.thread_pool.start(worker)

    def recreate_docker_container(self) -> None:
        logger.info(f"User clicked the recreate container button for {self.model.name}")
        self.view.start_progress_bar()

        worker = Worker(self.model.recreate_docker_container)
        worker.signals.finished.connect(self.view.stop_progress_bar)
        self.thread_pool.start(worker)

    def env_var_changed(self, name: str, value: str) -> None:
        """
        Updates the environment variable in the model when the user changes it in the
        view.
        :param name: The name of the setting/environment variable to change/add.
        :param value: The new value of the setting/environment variable.
        """
        self.model.update_values(name, value)


def main():
    config_io = ConfigIO()
    script_runner = ScriptAdapter(config_io)
    manager = OperateMachine(script_runner)
    machine_selector = MachineSelector(manager)
    machine_creator = MachineCreator(machine_selector)

    # Get the YmlDockerComponent for shadobox
    yml_component = machine_selector.yaml_parser.get_yaml_component(  # noqa: E501
        "shadobox", "sigray_base"
    )
    machine = "mx-4127"

    # Load machine settings for variable evaluation
    evaluated_settings = manager.get_evaluated_environment(machine)
    context = DockerComponent(
        yml_component=yml_component,
        machine_name=machine,
        machine_creator=machine_creator,
        evaluated_settings=evaluated_settings,
    )
    test_model = DockerComponentModel(context)
    test_view = DockerComponentView()
    controller = DockerComponentController(test_model, test_view)

    test_view.show()
    return controller


if __name__ == "__main__":
    open_widget(main)
