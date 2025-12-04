from pathlib import Path
from typing import DefaultDict

from cider.core.constants import DockerServiceInfo
from cider.core.version_constants.base_version_constants import VersionConstants
from cider.core.version_handler import CiderVersions


class VersionConstants_0_50_0(VersionConstants):
    def __init__(self, root_path: Path):
        super().__init__(root_path)

        self.COMPONENTS_FOLDER = self.root_path / "components"
        self.HDF5_FOLDER = self.COMPONENTS_FOLDER / "hdf5"
        self.SETTINGS_FOLDER = self.root_path / "settings"
        self.MACHINE_COMPOSE_FOLDER = self.root_path / "machines"
        self.SAVE_FOLDER = self.root_path / "saves"
        self.MACHINE_SERVICE_FILES_FOLDER = self.root_path / "machine_service_files"
        self.BASE_MACHINE_FOLDER = self.MACHINE_COMPOSE_FOLDER

        self.BASE_ENVIRONMENT_STEM = self.common_settings_file.name
        self.BASE_MACHINE_GLOB = "*base*.yml"
        self.CURRENT_CONFIG_STEM = "selected_machine.config"

    @property
    def machine_files(self) -> list[Path]:
        """
        Version 0.50.0 had very scattered machine files so we will not be dealing with
        defining all of them. Meaning you cannot stop at version 0.50.0, when
        migrating.

        :return: An empty list.
        """
        return []

    @property
    def common_settings_file(self) -> Path:
        return self.SETTINGS_FOLDER / "Docker_env.list"

    @property
    def version(self) -> str:
        return CiderVersions.version_0_50_0

    def get_config_file_path(self, serial_number: str) -> Path:
        """
        Get the config file for a machine in the settings folder.
        :param serial_number: The serial number of the machine.
        :return: The path to the machine's config file.
        """
        config_file = self.SETTINGS_FOLDER / f"{serial_number}.config"

        return config_file

    def get_machine_compose_file_path(self, machine_alias: str) -> Path:
        """
        Gets the compose file for a machine. Will default to the new compose file
        location in /settings/machines/... if that doesn't exist then it will look for
        it with the old format.
        :param machine_alias: The alias the machine uses.
        :return: The path to the machine's compose file.
        """

        return self.MACHINE_COMPOSE_FOLDER / f"compose.{machine_alias}.yml"

    def get_system_save_folder(self, serial_number: str) -> Path:
        """
        Gets the system save folder for a machine.
        :param serial_number: The serial number of the machine.
        :return: The path to the machine's system save folder.
        """
        return self.SAVE_FOLDER / serial_number

    def get_machine_service_file_path(self, machine_alias: str) -> Path:
        """
        Gets the systemd service file for a machine.
        :param machine_alias: The alias the machine uses.
        :return: The path to the machine's systemd service file.
        """
        return self.MACHINE_SERVICE_FILES_FOLDER / f"{machine_alias}_service.sh"

    def get_base_machine_dir(self) -> Path:
        """
        Gets the base machine directory for a machine. This is the directory that
        contains the base machine compose file.
        :return: The path to the base machine directory.
        """
        return self.MACHINE_COMPOSE_FOLDER

    def create_version_variation_dict(self) -> dict[str, list[str]]:
        component_variations = DefaultDict(
            list,
            {
                "medm": [
                    "$CIDER_REPO/components/medm/$MEDM_VARIATION/start_medm_screens.sh",
                    "$CIDER_REPO/components/medm/$MEDM_VARIATION/all_adl",
                ],
                "photonic": [
                    "$CIDER_REPO/components/photonic/$PHOTONIC_VARIATION/"
                    "camera_properties.db",
                ],
                "qd": [
                    "$CIDER_REPO/components/qd/$QD_VARIATION/hdfdefs",
                    "$CIDER_REPO/components/qd/$QD_SETTINGS/settings",
                    "$CIDER_REPO/components/qd/$QD_VARIATION/st.cmd",
                ],
                "pxm1": [
                    "$CIDER_REPO/components/pxm1/$PXM1_GEN2_VARIATION/st.cmd",
                    "$CIDER_REPO/components/pxm1/$PXM1_GEN2_VARIATION/srps.txt",
                    "$CIDER_REPO/components/pxm1/$PXM1_GEN2_VARIATION/"
                    "auto_positions.req",
                    "$CIDER_REPO/components/pxm1/$PXM1_GEN2_VARIATION/"
                    "auto_settings.req",
                ],
                "apx1": [
                    "$CIDER_REPO/components/apx1/$MOTION_VARIATION/st.cmd",
                    "$CIDER_REPO/components/apx1/$MOTION_VARIATION/post.cfg",
                    "$CIDER_REPO/components/apx1/$MOTION_VARIATION/auto_positions.req",
                    "$CIDER_REPO/components/apx1/$MOTION_VARIATION/auto_settings.req",
                ],
                "xrf1": [
                    "$CIDER_REPO/components/xrf1/$MOTION_VARIATION/st.cmd",
                    "$CIDER_REPO/components/xrf1/$MOTION_VARIATION/auto_settings.req",
                ],
                "flir": [
                    "$CIDER_REPO/components/aravis/flir/$FLIR_VARIATION/"
                    "auto_settings.req",
                    "$CIDER_REPO/components/aravis/flir/$FLIR_VARIATION/start_iocs.sh",
                ],
                "shadobox": [
                    "$CIDER_REPO/components/shadobox/$SHADOBOX_VARIATION/"
                    "Shadobox_XRM_Attributes.xml",
                    "$CIDER_REPO/components/shadobox/$SHADOBOX_VARIATION/"
                    "Shadobox_XRM_Structure.xml",
                    "$CIDER_REPO/components/shadobox/$SHADOBOX_VARIATION/"
                    "camera_properties.db",
                ],
                "tucsen": [
                    "$CIDER_REPO/components/tucsen/$TUCSEN_VARIATION/"
                    "Tucsen_XRM_Attributes.xml",
                    "$CIDER_REPO/components/tucsen/$TUCSEN_VARIATION/"
                    "Tucsen_XRM_Structure.xml",
                    "$CIDER_REPO/components/tucsen/$TUCSEN_VARIATION/"
                    "camera_properties.db",
                ],
                "ximea": [
                    "$CIDER_REPO/components/ximea/$XIMEA_VARIATION/camera_properties.db"
                ],
            },
        )
        return component_variations

    def create_hdf5_variation_dict(self) -> dict[str, DockerServiceInfo]:
        return {}

    def create_defect_variation_dict(self) -> dict[str, DockerServiceInfo]:
        return {}
