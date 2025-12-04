from pathlib import Path

from cider.core.constants import ComponentType, DockerServiceInfo
from cider.core.version_constants.base_version_constants import VersionConstants
from cider.core.version_handler import CiderVersions


class VersionConstants_1_0_0(VersionConstants):
    def __init__(self, root_path: Path):
        super().__init__(root_path)

        self.COMPONENTS_FOLDER = self.root_path / "components"
        self.SETTINGS_FOLDER = self.root_path / "settings"
        self.COMMON_SETTINGS_FOLDER = self.SETTINGS_FOLDER / "common"
        self.MACHINE_SETTINGS_FOLDER = self.SETTINGS_FOLDER / "machines"
        self.HDF5_FOLDER = self.COMMON_SETTINGS_FOLDER / "hdf5"
        self.DEFECTS_FOLDER = self.COMMON_SETTINGS_FOLDER / "defect_files"

        self.DEFAULT_COMPONENT_BIND_MOUNT_ROOT = (
            self.MACHINE_SETTINGS_FOLDER / "$MACHINE_SERIAL" / "components"
        )
        self.SELECTED_MACHINE_FILE = (
            self.SETTINGS_FOLDER / "current_machine" / "environment.config"
        )

    @property
    def machine_files(self) -> list[Path]:
        return [
            self.SETTINGS_FOLDER / "machines",
            self.SETTINGS_FOLDER / "common",
        ]

    @property
    def common_settings_file(self) -> Path:
        return self.SETTINGS_FOLDER / "base_environment.config"

    @property
    def version(self) -> str:
        return CiderVersions.version_1_0_0

    def get_machine_folder(self, serial_number: str) -> Path:
        return self.MACHINE_SETTINGS_FOLDER / serial_number

    def get_config_file_path(self, serial_number: str) -> Path:
        return self.get_machine_folder(serial_number) / "environment.config"

    def get_machine_compose_file_path(self, serial_number: str) -> Path:
        return self.get_machine_folder(serial_number) / "compose.yml"

    def get_system_save_folder(self, serial_number: str) -> Path:
        return self.get_machine_folder(serial_number) / "saves"

    def get_machine_service_file_path(self, serial_number: str) -> Path:
        return self.get_machine_folder(serial_number) / "service.sh"

    def get_machine_components_folder(self, serial_number: str) -> Path:
        return self.get_machine_folder(serial_number) / "components"

    def get_hdf5_file_folder(self, component: str, variation: str) -> Path:
        return self.HDF5_FOLDER / component / variation

    def get_defect_file_folder(
        self, component: ComponentType, detector_id: str
    ) -> Path:
        return self.DEFECTS_FOLDER / component.value / detector_id

    def get_base_machine_dir(self) -> Path:
        return self.MACHINE_SETTINGS_FOLDER / "base_machine"

    def create_version_variation_dict(self) -> dict[str, list[str]]:
        return {}

    def create_hdf5_variation_dict(self) -> dict[str, DockerServiceInfo]:
        hdf5_variation_dict = {
            "photonic": DockerServiceInfo(
                service_name="photonic",
                variation_key="PHOTONIC_VARIATION",
                bind_mount_update_stem="photonic/hdf5",
                new_bind_mount_path="$CIDER_REPO/hdf5/photonic",
                file_names=["PS_XRM_Attributes.xml", "PS_XRM_Structure.xml"],
            ),
            "tucsen": DockerServiceInfo(
                service_name="tucsen",
                variation_key="TUCSEN_VARIATION",
                bind_mount_update_stem="tucsen/hdf5",
                new_bind_mount_path="$CIDER_REPO/hdf5/tucsen",
                file_names=["Tucsen_XRM_Attributes.xml", "Tucsen_XRM_Structure.xml"],
            ),
            "shadobox": DockerServiceInfo(
                service_name="shadobox",
                variation_key="SHADOBOX_VARIATION",
                bind_mount_update_stem="$MACHINE_SERIAL/components/shadobox/"
                "Shadobox_XRM",
                new_bind_mount_path="$CIDER_REPO/hdf5/shadobox/"
                "$SHADOBOX_VARIATION/Shadobox_XRM",
                file_names=[
                    "Shadobox_XRM_Attributes.xml",
                    "Shadobox_XRM_Structure.xml",
                ],
            ),
            "ximea": DockerServiceInfo(
                service_name="ximea",
                variation_key="MACHINE",
                bind_mount_update_stem="ximea/hdf5",
                new_bind_mount_path="$CIDER_REPO/hdf5/ximea",
                file_names=[
                    "Ximea_XRM_Attributes.xml",
                    "Ximea_XRM_Structure.xml",
                ],
            ),
            "eiger": DockerServiceInfo(
                service_name="eiger",
                variation_key="MACHINE_SERIAL",
                bind_mount_update_stem="eiger/hdf5",
                new_bind_mount_path="$CIDER_REPO/hdf5/eiger",
                file_names=["Eiger_XRM_Attributes.xml", "Eiger_XRM_Structure.xml"],
            ),
        }
        return hdf5_variation_dict

    def create_defect_variation_dict(self) -> dict[str, DockerServiceInfo]:
        defect_variation_dict = {
            "photonic": DockerServiceInfo(
                service_name="photonic",
                variation_key="PHOTONIC_SERIAL",
                bind_mount_update_stem="photonic/defect_files",
                new_bind_mount_path="$CIDER_REPO/defect_files/photonic",
            ),
            "tucsen": DockerServiceInfo(
                service_name="tucsen",
                variation_key="",
                bind_mount_update_stem="tucsen/defect_files",
                new_bind_mount_path="$CIDER_REPO/defect_files/tucsen",
            ),
            "shadobox": DockerServiceInfo(
                service_name="shadobox",
                variation_key="SBOX_SN",
                bind_mount_update_stem="shadobox/defect_files",
                new_bind_mount_path="$CIDER_REPO/defect_files/shadobox",
            ),
            "ximea": DockerServiceInfo(
                service_name="ximea",
                variation_key="XIMEA_SERIAL",
                bind_mount_update_stem="ximea/defect_files",
                new_bind_mount_path="$CIDER_REPO/defect_files/ximea",
            ),
            "eiger": DockerServiceInfo(
                service_name="eiger",
                variation_key="EIGER_SERIAL",
                bind_mount_update_stem="eiger/defect_files",
                new_bind_mount_path="$CIDER_REPO/defect_files/eiger",
            ),
        }
        return defect_variation_dict
