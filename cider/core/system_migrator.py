import logging
from pathlib import Path
from typing import Dict, Set

from cider.core.config_io import ConfigIO

logger = logging.getLogger(__name__)


class SystemMigrator:
    """
    Class for testing that migrations to CIDER were performed correctly.
    """

    @staticmethod
    def _remove_non_pvs_from_parsed_autosave_files(pv_names: Set[str]) -> None:
        """
        Remove lines that are not PVs from parsed autosave files.
        :param pv_names: Set of Pv names parsed from autosave files
        """

        # Remove autosave headers containing dates and number of un-connected channels
        pv_names.discard("#")
        pv_names.discard("!")

        # Remove autosave end tag
        pv_names.discard("<END>")

    def __init__(self, config_io: ConfigIO) -> None:
        self.config_io = config_io

        current_machine = self.config_io.get_current_machine()
        self.saved_autosave_folder = (
            self.config_io.constants.get_system_save_folder(current_machine)
            / "autosave"
        )

    @property
    def used_data_folder(self) -> Path:
        return self.config_io.constants.IOC_DATA

    def get_used_pv_names_from_autosave(self) -> Dict[str, Set[str]]:
        """
        Get the names of the PVs that we are currently saving in autosave.
        :return: Sets of PV names separated by component
        """
        pvs_by_component = {}

        for component_folder in self.used_data_folder.iterdir():
            component_autosave_folder = component_folder / "autosave"
            pvs_by_component[component_folder.name] = self.get_pv_names_from_autosave(
                component_autosave_folder
            )
        return pvs_by_component

    def get_saved_pv_names_from_autosave(self) -> Dict[str, Set[str]]:
        """
        Get the names of PVs that are saved for the current system.
        :return: Dict of component names with all their PV names
        """
        pvs_by_component = {}

        for component_folder in self.saved_autosave_folder.iterdir():
            pvs_by_component[component_folder.name] = self.get_pv_names_from_autosave(
                component_folder
            )

        return pvs_by_component

    def get_pv_names_from_autosave(self, autosave_folder: Path) -> Set[str]:
        """
        Get PV names from the most recent autosave files in a folder.
        :param autosave_folder: Path to the folder containing autosave *.sav files.
        :return: Set of all PV names
        """
        pvs = set()
        autosave_files = autosave_folder.glob("*.sav")
        try:
            for file in autosave_files:
                text = file.read_text()

                # Only get the first word from each newline
                lines = text.split("\n")
                pv_names = {line.split(" ")[0] for line in lines}
                pvs.update(pv_names)

            self._remove_non_pvs_from_parsed_autosave_files(pvs)
            return pvs
        except Exception as e:
            logger.error(e)
            raise
