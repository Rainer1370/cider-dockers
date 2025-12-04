import logging
import os
import shutil
from dataclasses import dataclass, field
from pathlib import Path

from cider.core.config_io import ConfigIO
from cider.core.constants import ComponentType, PathConstants
from cider.core.docker_compose_file_manager import DockerComposeFileManager
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector
from cider.core.yaml_parser import YamlParser

logger = logging.getLogger(__name__)


class DriverUpdateCreator:
    EXTENSION = "zip"

    def __init__(
        self, output_folder: Path, filename: str | None = None, dry_run: bool = False
    ) -> None:
        self._output_folder = output_folder

        if filename is None:
            filename = self.output_folder.name

        self.zip_file = self.get_zip_file(filename)
        self.dry_run = dry_run

    @property
    def output_folder(self) -> Path:
        return self._output_folder

    @output_folder.setter
    def output_folder(self, value: Path) -> None:
        self._output_folder = value
        self.zip_file = self.get_zip_file(self.zip_file.stem)

    def get_zip_file(self, filename: str) -> Path:
        file = self.output_folder.parent / f"{filename}.{self.EXTENSION}"
        return file

    def include(self, path: Path) -> None:
        """
        Copy a file or folder to the output folder.
        :param path: Path to the file or folder we want to copy.
        """
        output_path = self.output_folder / path.name
        if path.is_dir():
            shutil.copytree(
                path,
                output_path,
                dirs_exist_ok=True,
                ignore_dangling_symlinks=True,
            )
        else:
            self.output_folder.mkdir(parents=True, exist_ok=True)
            shutil.copy(path, output_path)

    def compress(self) -> None:
        """
        Compress the output folder into a zip file and remove the
        temporary output folder. This will not compress anything if the zip file
        already exists.
        """
        if self.zip_file.exists():
            logger.error(f"Zip file {self.zip_file.name} already exists.")
            return

        shutil.make_archive(str(self.output_folder), self.EXTENSION, self.output_folder)
        if not self.zip_file.exists():
            raise RuntimeError(f"Failed to create zip file {self.zip_file}")

        # Remove the original folder
        shutil.rmtree(self.output_folder)

        logger.info(f"Generated update at {self.zip_file}")


@dataclass
class ShadoboxDriverUpdatePaths:
    constants: PathConstants = PathConstants()
    parent_folder: Path = Path("/mnt/build1/Releases/CIDER/Shadobox and Motion Drivers")

    # Post init variables
    iocs: Path = field(init=False)
    shadobox_driver: Path = field(init=False)
    version: str = field(init=False)
    defect_files: Path = field(init=False)
    shared_dependencies: Path = field(init=False)
    update_creator: DriverUpdateCreator = field(init=False)

    def __post_init__(self) -> None:
        self.defect_files = self.constants.get_component_defect_files_folder(
            ComponentType.SHADOBOX
        )
        self.iocs = self.constants._cider_root / "iocs"
        self.shadobox_driver = self.iocs / "adteledyne"
        self.version = self.get_version()

        self.shared_dependencies = self.parent_folder / "Shared Dependencies"
        self.output_folder = self.parent_folder / f"Shadobox {self.version}"

    def get_version(self) -> str:
        """
        Get the version number from adteledyne.
        :return: Version number of the driver (e.g. 1.9.7)
        """
        file_with_version = self.shadobox_driver / "teledyneApp/src/shadobox.h"
        version_prefix = "#define DRIVER_"
        version = []

        try:
            with open(file_with_version) as f:
                for line in f:
                    # Found all the version numbers
                    if len(version) >= 3:
                        break

                    if version_prefix in line:
                        version.append(line.split()[2])
        except FileNotFoundError:
            logger.error(
                f"{file_with_version.name} not found in adteledyne. Please "
                f"initialize the adteledyne submodule"
            )
            raise

        if len(version) < 3:
            raise RuntimeError("Version number not found in adteledyne.")
        return ".".join(version)


class ShadoboxDriverUpdate:
    """
    Class for generating the files required for updating the shadobox driver
    and motion drivers (pxm1_gen2 and apx1) manually.
    This will become obsolete when all systems can use the CIDER installer to update.
    TODO: Get rid of this whole class and its corresponding bash script after CS-431
    is completed.
    """

    def __init__(self) -> None:
        self.driver_paths = ShadoboxDriverUpdatePaths()
        output_folder = self.driver_paths.output_folder
        self.updater = DriverUpdateCreator(output_folder, output_folder.name)
        self.drivers = [
            self.shadobox_driver,
            self.driver_paths.iocs / "apx1",
            self.driver_paths.iocs / "pxm1_gen2",
        ]

    @property
    def output_folder(self) -> Path:
        return self.updater.output_folder

    @output_folder.setter
    def output_folder(self, path: Path) -> None:
        self.updater.output_folder = path

    @property
    def output_file(self) -> Path:
        return self.updater.zip_file

    @property
    def shadobox_driver(self) -> Path:
        return self.driver_paths.shadobox_driver

    @property
    def dry_run(self) -> bool:
        return self.updater.dry_run

    @dry_run.setter
    def dry_run(self, value: bool) -> None:
        self.updater.dry_run = value

    def add_all_files(self) -> None:
        """
        Add all files required for performing driver updates to the output folder.
        """
        for driver in self.drivers:
            if not driver.exists():
                raise RuntimeError(f"Driver folder {driver.name} does not exist.")

            self.updater.include(driver)

        self.updater.include(self.driver_paths.shared_dependencies)
        self.updater.include(self.driver_paths.defect_files)

    def generate_update(self) -> None:
        """
        Generate the update folder for the shadobox driver.
        """
        logger.info(
            f"Creating an update for shadobox driver version "
            f"{self.driver_paths.version}"
        )
        if self.output_file.exists():
            logger.info(
                f"Update for driver version {self.driver_paths.version} already exists."
            )
            return

        self.add_all_files()
        self.updater.compress()


class ShadoboxDriverUpdateWithDockerImage:
    """
    Generates a shadobox driver update that uses a docker image to update the driver.
    This is to be used on systems that have docker installed, but cannot use the
    CIDER installer to update the driver.
    """

    def __init__(self) -> None:
        self.driver_paths = ShadoboxDriverUpdatePaths()

        output_folder = self.driver_paths.output_folder.with_name(
            self.driver_paths.output_folder.name + " (docker image)"
        )
        self.updater = DriverUpdateCreator(output_folder)

        config_io = ConfigIO()
        self.script_runner = ScriptAdapter(config_io)
        self.yaml_parser = YamlParser(config_io)
        self.operate_machine = OperateMachine(self.script_runner)
        machine_selector = MachineSelector(self.operate_machine)
        machine_creator = MachineCreator(machine_selector)
        self.machine_manager = DockerComposeFileManager(machine_creator)

    @property
    def output_folder(self) -> Path:
        return self.updater.output_folder

    @output_folder.setter
    def output_folder(self, path: Path) -> None:
        self.updater.output_folder = path

    @property
    def update_script(self) -> Path:
        return (
            self.driver_paths.constants._cider_root
            / "scripts/shadobox_updater_with_docker_image/update.sh"
        )

    def export_docker_image(self) -> None:
        """
        Export the current shadobox docker image as a tar file. Its version tag will
        be 'latest'. For example, if:
            - The current driver version is 1.10.0
            The docker image tag is sigray/iocs/shadobox:1.0.0

        The saved image will have a tag of sigray/iocs/shadobox:latest
        """
        image_name = "shadobox"
        result = self.machine_manager.machine.export_image(
            image_name, new_tag="latest", destination_folder=self.output_folder
        )

        if not result.is_success():
            logger.error(result.error)

            image_path = (
                self.machine_manager.machine.docker_manager.get_image_file_path(
                    image_name, self.output_folder
                )
            )
            if image_path.exists():
                logger.error("Removing incomplete docker image file.")
                image_path.unlink()

            raise RuntimeError

    def generate_update(self) -> None:
        """
        Generate the shadobox driver updater.
        """
        if self.updater.zip_file.exists():
            logger.info(
                f"Update for driver version {self.driver_paths.version} already exists."
            )
            return

        self.export_docker_image()
        self.updater.include(self.update_script)
        self.updater.compress()


if __name__ == "__main__":
    # Setting this manually here, because this script must be run with root due to
    # file permissions of build1, so this env var isn't found
    # Must be called before set_up_logger import because that access this env var
    # TODO: Remove this when build1 allows other users to write to the folder
    os.environ["CIDER_REPO"] = str(Path(__file__).parent.parent.parent)

    from cider.core.logger import set_up_logger

    set_up_logger(__name__)
    driver_update = ShadoboxDriverUpdate()
    driver_update.generate_update()

    driver_update = ShadoboxDriverUpdateWithDockerImage()
    driver_update.generate_update()
