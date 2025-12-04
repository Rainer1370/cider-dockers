import logging
from pathlib import Path

from cider.core.machine_file_migrator import MachineFileMigrator
from cider.core.migration_versions.base_updater import AbstractVersionUpdater
from cider.core.version_constants.version_constants_1_1_2 import VersionConstants_1_1_2
from cider.core.version_handler import MachineVersionInfo

logger = logging.getLogger(__name__)


class VersionUpdater_1_1_2(AbstractVersionUpdater):
    MEER_FIRMWARE_VARIATION_KEY = "MEER_FIRMWARE_VARIATION"
    MEER_FIRMWARE_VARIATION_VALUE = "5.0.0"

    def __init__(
        self,
        machine_file_migrator: MachineFileMigrator,
        machine_version_data: MachineVersionInfo,
        root_path: Path | None = None,
        is_final_machine: bool = False,
    ):
        super().__init__(
            machine_file_migrator, machine_version_data, root_path, is_final_machine
        )

    @property
    def current_version(self) -> VersionConstants_1_1_2:
        return VersionConstants_1_1_2(self.root_path)

    @property
    def next_version(self) -> VersionConstants_1_1_2:
        return VersionConstants_1_1_2(self.root_path)

    def set_machine_meer_firmware_variation(self) -> None:
        """
        Sets the meer firmware variation key in the machine's config file since the
        default will be higher than what this machine supports.
        """
        config_path = self.machine_version_data.machine_config_path
        has_variation = self.config_io.get_key_in_config(
            self.machine_name, self.MEER_FIRMWARE_VARIATION_KEY, config_path=config_path
        )
        if has_variation:
            logger.info(
                f"MEER firmware variation already set for {self.machine_name}. "
                f"Skipping."
            )
            return

        logger.info(
            f"Setting {self.MEER_FIRMWARE_VARIATION_KEY} to "
            f"{self.MEER_FIRMWARE_VARIATION_VALUE} in "
            f"{self.machine_name} config."
        )
        self.config_io.set_key_in_config(
            self.machine_name,
            self.MEER_FIRMWARE_VARIATION_KEY,
            self.MEER_FIRMWARE_VARIATION_VALUE,
            config_path=config_path,
        )

    def update(self, skip_base_files: bool = False) -> None:
        self.set_machine_meer_firmware_variation()

        self.update_machine_version_number(self.machine_version_data)

    def post_update(self, is_final_machine: bool) -> None:
        pass
