from abc import ABC, abstractmethod

from cider.core.utils.result import Result


class DockerComponentState(ABC):
    """
    Represents a specific state for a docker component. Handles
    updating itself and transitioning its state to the next one.
    Uses the State design pattern.
    Source: https://refactoring.guru/design-patterns/state
    """

    # Putting the type hint in quotes to prevent circular imports
    def __init__(self, handler: "DockerComponentStateHandler") -> None:  # noqa: F821
        self.handler = handler
        self.result = Result.Ok()

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}: {self.result.success} - {self.result.error}"

    @property
    @abstractmethod
    def name(self) -> str:
        raise NotImplementedError("Subclasses must implement this property.")

    @property
    def success(self) -> bool:
        return self.result.success is True

    @abstractmethod
    def update(self) -> None:
        """
        Update the status of the component.
        """
        raise NotImplementedError("Subclasses must implement this method.")

    def fix_state(self) -> None:
        """
        Optional method to fix the state of the component.
        """


class DeviceConnectionState(DockerComponentState):
    @property
    def name(self) -> str:
        return "Device is connected"

    def update(self) -> None:
        self.result = self.handler.is_connected()


class DockerRunningState(DockerComponentState):
    @property
    def name(self) -> str:
        return "Docker container is running"

    def update(self) -> None:
        self.result = self.handler.is_running()

    def fix_state(self) -> None:
        self.handler.component.recreate_docker_container()
        self.update()


class RunFilesState(DockerComponentState):
    @property
    def name(self) -> str:
        return "Run files were created correctly"


class RunFilesPermissionsState(RunFilesState):
    def update(self) -> None:
        self.result = self.handler.check_run_files_permissions()
        self.change_state()

    def fix_state(self) -> None:
        self.handler.component.recreate_docker_container()
        self.handler.set_file_permissions()
        self.update()

    def change_state(self) -> None:
        if self.success:
            new_state = IocFilesCreationState(self.handler)
            self.handler.change_state(new_state)


class IocFilesCreationState(RunFilesState):
    def update(self) -> None:
        self.result = self.handler.check_ioc_files_were_created()
        self.change_state()

    def fix_state(self) -> None:
        self.handler.component.recreate_docker_container()
        self.update()

    def change_state(self) -> None:
        if self.success:
            new_state = IocFilesRecentlyCreatedState(self.handler)
            self.handler.change_state(new_state)


class IocFilesRecentlyCreatedState(RunFilesState):
    def update(self) -> None:
        self.result = self.handler.check_ioc_files_were_recently_created()
        self.change_state()

    def fix_state(self) -> None:
        self.handler.component.recreate_docker_container()
        self.update()

    def change_state(self) -> None:
        if self.success:
            new_state = AutosavePVState(self.handler)
            self.handler.change_state(new_state)


class AutosavePVState(RunFilesState):
    def update(self) -> None:
        self.result = self.handler.autosave_pvs_match_ioc()
        self.change_state()

    def change_state(self) -> None:
        if self.success:
            new_state = AutosaveMatchesSnapshotState(self.handler)
            self.handler.change_state(new_state)


class AutosaveMatchesSnapshotState(RunFilesState):
    def update(self) -> None:
        self.result = self.handler.autosave_matches_checkpoint()


class AnodesExistState(DockerComponentState):
    @property
    def name(self) -> str:
        return "All anodes exist in the system"

    def update(self) -> None:
        self.result = self.handler.check_anode_pvs_exist()
