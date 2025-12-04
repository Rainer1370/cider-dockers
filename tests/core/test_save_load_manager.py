import shutil
from collections.abc import Iterable
from pathlib import Path

import pytest

from cider.core.config_io import ConfigIO
from cider.core.constants import ComponentType
from cider.core.machine_creator import MachineCreator
from cider.core.operate_machine import OperateMachine
from cider.core.save_load_manager import SaveLoadData, SaveLoadManager
from cider.core.script_adapter import ScriptAdapter
from cider.core.select_settings import MachineSelector

test_components = ["pxm1", "mcdaq-e1608", "mcdaq-etc"]
test_components_with_timestamps = [
    (test_components[0], "August 9, 2024-10:10:31"),
    (test_components[1], "June 18, 2025-09:35:25"),
]


class TestSaveSettings:
    _pv_component = ComponentType.QD
    _non_existent_save_file = "NONEXISTENT_FILE.sav"
    _pv_save_file = "auto_settings.sav"
    _int_pv = "XSPRESS3-EXAMPLE:HDF1:FileNumber"
    _str_array_pv = "XSPRESS3-EXAMPLE:HDF1:XMLFileName"
    _search_issued_pv = "XSPRESS3-EXAMPLE:MCA3ROI:TSNumPoints"

    @pytest.fixture(autouse=True)
    def setup(self, constants, tmp_path):
        self.constants = constants
        self.temp_dir = tmp_path

        mock_data = constants.TEST_DATA_FOLDER / "autosave_data"
        constants.IOC_DATA = tmp_path / mock_data.name
        shutil.copytree(mock_data, constants.IOC_DATA)

        test_machine = "autosave-machine"
        test_machine_folder = constants.TEST_DATA_FOLDER / test_machine
        shutil.copytree(
            test_machine_folder, constants.MACHINE_SETTINGS_FOLDER / test_machine
        )

        config_io = ConfigIO(self.constants)
        script_adapter = ScriptAdapter(config_io)

        docker_manager = OperateMachine(script_adapter)
        machine_selector = MachineSelector(docker_manager)
        machine_creator = MachineCreator(machine_selector)

        self.save_load_manager = SaveLoadManager(machine_creator)
        self.machine_to_save_to = "autosave-machine"

    @property
    def save_load_data(self) -> SaveLoadData:
        return self.save_load_manager.save_load_data

    @save_load_data.setter
    def save_load_data(self, value: SaveLoadData):
        self.save_load_manager.save_load_data = value

    @property
    def selected_component(self) -> str:
        return self.save_load_manager.component

    @selected_component.setter
    def selected_component(self, value: str):
        self.save_load_manager.component = value

    @property
    def source_dir(self) -> str:
        return self.save_load_manager.source_dir

    @source_dir.setter
    def source_dir(self, value: str):
        self.save_load_manager.source_dir = value

    @property
    def files_to_save(self):
        return self.save_load_manager.files_to_save

    @files_to_save.setter
    def files_to_save(self, value: set[str]):
        self.save_load_manager.files_to_save = value

    @property
    def machine_to_save_to(self) -> str:
        return self.save_load_manager.machine_to_save_to

    @machine_to_save_to.setter
    def machine_to_save_to(self, value: str):
        self.save_load_manager.machine_to_save_to = value

    @property
    def selected_timestamp(self) -> str:
        return self.save_load_manager.timestamp

    @selected_timestamp.setter
    def selected_timestamp(self, value: str):
        self.save_load_manager.timestamp = value

    @property
    def currently_used_settings(self):
        return self.save_load_manager.CURRENTLY_USED_SETTINGS

    @property
    def script_runner(self) -> ScriptAdapter:
        return self.save_load_manager.script_runner

    @pytest.mark.parametrize("component", test_components)
    def test_component_autosave_path_is_correct(self, component: str) -> None:
        """
        Tests the component path for ioc_data and machines for autosave and non-autosave
        paths. The autosave path only applies to the component path, as the machines
        component files are in an autosave folder already unlike in IOC_DATA.
        """
        machine_data = self.save_load_manager.create_machine_data(
            self.save_load_manager.CURRENTLY_USED_SETTINGS
        )
        component_path = machine_data.get_component_folder(component)
        expected_path = self.constants.IOC_DATA / component / "autosave"

        assert component_path == expected_path

    def test_machine_path_is_correct(self) -> None:
        """
        Tests the machine path for machines for autosave and non-autosave folders.
        """
        machine_path = self.save_load_manager.get_machine_path(self.machine_to_save_to)
        machine_save_folder = (
            self.constants.MACHINE_SETTINGS_FOLDER / self.machine_to_save_to / "saves"
        )
        assert machine_path == machine_save_folder

        machine_path = self.save_load_manager.get_machine_path(
            self.machine_to_save_to, is_autosave=True
        )
        assert machine_path == machine_save_folder / "autosave"

    def test_machine_component_path_is_correct(self) -> None:
        component = "pxm1"
        machine_path = self.save_load_manager.get_machine_path(self.machine_to_save_to)
        machine_component_path = (
            self.save_load_manager._destination_machine.get_component_folder(component)
        )
        assert machine_component_path == machine_path / "autosave" / component

    def test_fetch_components_in_machine(self) -> None:
        """
        Tests that the manager fetches all the components present in both the source and
        machine to save to.
        """
        components = [
            self.save_load_manager.ALL_COMPONENTS,
            "mcdaq-e1608",
            "mcdaq-etc",
            "pxm1",
            "tomoscan",
        ]

        self.source_dir = self.save_load_manager.CURRENTLY_USED_SETTINGS
        actual_components = self.save_load_manager.fetch_common_components_in_machine()
        assert actual_components == components

    @pytest.mark.parametrize(
        "component, timestamp",
        [
            (test_components[0], ""),
            (test_components[1], ""),
        ]
        + test_components_with_timestamps,
    )
    def test_fetch_valid_files(self, component: str, timestamp: str) -> None:
        """
        Tests that the manager fetches all the valid files in the machine to save to.
        """
        self.source_dir = self.save_load_manager.CURRENTLY_USED_SETTINGS
        self.selected_timestamp = timestamp
        component_path = self.save_load_manager._source_machine.get_component_folder(
            component
        )

        if timestamp:
            timestamp_suffix = "_" + self.save_load_manager.construct_timestamp(
                timestamp
            )
        else:
            timestamp_suffix = ""

        files = set()
        expected_suffix = f".sav{timestamp_suffix}"
        for file in component_path.rglob("*.sav*"):
            if file.suffix == expected_suffix:
                name = self.save_load_manager.get_filename_without_timestamp(file)
                files.add(name)

        assert len(files) > 0
        actual_files = self.save_load_manager.fetch_valid_files(component).keys()
        assert actual_files == files

    def read_component_in_machine(
        self,
        source_dir: str,
        component: str,
        timestamp: str = "",
        only_files_to_save: bool = False,
    ) -> dict[str, str]:
        """
        Reads the files for a single component from the source directory which can be
        a machine or IOC_DATA.
        :param source_dir: The source directory/machine to read files from
        :param component: The component to read files from.
        :param timestamp: An optional timestamp for the file to read from.
        :param only_files_to_save: A boolean stating to only read files found in the
         files_to_save attribute.
        :return: A dictionary consisting of {
            File: TXT_DATA
            File: TXT_DATA
            ...
        }
        """
        file_data = {}
        if component == self.save_load_manager.ALL_COMPONENTS:
            return file_data

        self.timestamp = timestamp
        source_machine = self.save_load_manager.create_machine_data(source_dir)
        autosave_files = source_machine.get_filenames_with_stripped_timestamps(
            component, timestamp
        )

        for formatted_name, filepath in autosave_files.items():
            file_data[formatted_name] = filepath.read_text()

        if only_files_to_save:
            for filename in file_data.copy():
                if filename not in self.files_to_save:
                    del file_data[filename]

        return file_data

    def read_components(
        self,
        machine_to_check: str,
        components: set[str] | list[str],
        only_files_to_save: bool = False,
    ) -> dict[str, dict[str, str]]:
        """
        Reads the files for the components given in the machine/IOC_DATA.
        :param machine_to_check: The machine/IOC_DATA to read all files from.
        :param components: The components to check within the machine.
        :param only_files_to_save: A boolean stating whether to read only files found
         in the files_to_save attribute.
        :return: A dictionary consisting of {
            Component_Name: {
                File: TXT_DATA
                File: TXT_DATA
                ...
            }
        }
        """
        component_dict = {}
        for component in components:
            component_data = self.read_component_in_machine(
                machine_to_check, component, only_files_to_save=only_files_to_save
            )
            if component_data:
                component_dict[component] = component_data
        return component_dict

    def fetch_all_saved_components_in_machine(self, source_dir: str) -> set[str]:
        """
        Fetches all the components in the machine.
        """
        machine_data = self.save_load_manager.create_machine_data(source_dir)
        return machine_data.get_components_with_files()

    def save_all_components(
        self, check_all_component_data: bool = True
    ) -> dict[str, dict[str, str]] | None:
        """
        Tests that the manager saves all the components in the machine to the selected
        machine.
        """
        # Set the selected component to ALL_COMPONENTS
        self.selected_component = self.save_load_manager.ALL_COMPONENTS

        # Fetch Components
        all_machine_components = (
            self.save_load_manager.fetch_common_components_in_machine()
        )

        all_machine_data = self.read_components(
            self.save_load_data.machine_to_save_to, all_machine_components
        )

        # Read the source data
        components = self.save_load_manager.update_components()
        source_data = self.read_components(self.source_dir, components)

        # Save Components
        self.save_load_manager.save_components()

        machine_data = self.read_components(
            self.save_load_data.machine_to_save_to, components
        )

        assert source_data == machine_data

        if check_all_component_data:
            all_machine_data.update(machine_data)
            actual_data = self.read_components(
                self.save_load_data.machine_to_save_to, all_machine_components
            )
            assert all_machine_data == actual_data
            return all_machine_data

        return {}

    def test_save_all_components(self) -> None:
        """
        Saves all the common components from IOC_DATA to another machine.
        """
        # Set Source Dir to IOC_DATA
        self.source_dir = self.save_load_manager.CURRENTLY_USED_SETTINGS
        self.save_all_components()

    def test_save_all_components_from_machine(self) -> None:
        """
        Saves all the common components from a machine to another machine.
        """
        # Set Source Dir to m2
        self.source_dir = "mfg-01"
        self.save_all_components()

    def save_single_component(self) -> None:
        """
        Tests that the manager saves a single component in the machine to the selected
        machine.
        """
        # Set the selected component to pxm1
        self.selected_component = "pxm1"

        # Find all like components in the source and machine to save to
        components = self.save_load_manager.update_components()

        all_machine_components = self.fetch_all_saved_components_in_machine(
            self.save_load_data.machine_to_save_to
        )
        all_machine_data = self.read_components(
            self.save_load_data.machine_to_save_to, all_machine_components
        )

        expected_result = self.read_components(
            self.save_load_data.machine_to_save_to, components
        )

        # Set the expected result of the save
        source_component_data = self.read_component_in_machine(
            self.source_dir, self.selected_component
        )
        expected_result[self.selected_component] = source_component_data

        # Make sure manual saves don't exist yet
        missing_files = self.get_missing_save_checkpoint_files(
            list(source_component_data.keys())
        )
        assert len(missing_files) == len(source_component_data.keys())

        # Save Components
        self.save_load_manager.save_components()

        # Read new files
        modified_machine_files = self.read_components(
            self.save_load_data.machine_to_save_to, components
        )
        assert expected_result == modified_machine_files

        all_machine_data.update(modified_machine_files)
        assert all_machine_data == self.read_components(
            self.save_load_data.machine_to_save_to, all_machine_components
        )

        # Each file should have a copy made with a suffix for automatic load
        # of manual saves
        missing_files = self.get_missing_save_checkpoint_files(
            source_component_data.keys()
        )
        assert missing_files == []

    def get_missing_save_checkpoint_files(self, filenames: Iterable[str]) -> list[str]:
        component_folder = (
            self.save_load_manager.currently_used_machine.get_component_folder(
                self.selected_component
            )
        )

        missing_files = []
        for file in filenames:
            manual_save_file = self.save_load_manager.get_save_checkpoint_file_path(
                component_folder / file
            )
            if not manual_save_file.exists():
                missing_files.append(manual_save_file.name)

        return missing_files

    def test_save_single_component(self) -> None:
        """
        Tests saving a single component from IOC_DATA to another machine.
        """
        # Set Source Dir to IOC_DATA
        self.source_dir = self.save_load_manager.CURRENTLY_USED_SETTINGS
        self.save_single_component()

    def test_save_single_component_from_machine(self) -> None:
        """
        Tests saving a single component from a machine to another machine.
        :return:
        """
        # Set Source Dir to a machine
        self.source_dir = "mfg-01"
        self.save_single_component()

    def save_single_file(self, component: str) -> None:
        """
        Tests that the manager saves a single file in the machine to the selected
        machine.
        """
        # Set the selected component to pxm1
        self.selected_component = component
        file_dictionary = self.save_load_manager.update_save_files()
        valid_files = file_dictionary[self.selected_component]

        selected_file = list(valid_files)[0]
        selected_filename = selected_file

        # Load Settings into SaveLoadData data class
        self.files_to_save = {selected_file}

        # Find all like components in the source and machine to save to
        machine_components = self.save_load_manager.fetch_common_components_in_machine()
        all_machine_components = self.fetch_all_saved_components_in_machine(
            self.save_load_data.machine_to_save_to
        )
        all_machine_data = self.read_components(
            self.save_load_data.machine_to_save_to, all_machine_components
        )

        # Set the expected result of the save
        source_files = self.read_component_in_machine(
            self.source_dir, self.selected_component
        )
        changed_file = source_files[selected_filename]

        expected_machine_files = self.read_components(
            self.save_load_data.machine_to_save_to, machine_components
        )
        expected_machine_files[self.selected_component][
            selected_filename
        ] = changed_file

        # Save Components
        self.save_load_manager.load_data(self.save_load_data)
        self.save_load_manager.save_components()

        # Read all the files in the machine
        modified_machine_files = self.read_components(
            self.save_load_data.machine_to_save_to, machine_components
        )
        assert expected_machine_files == modified_machine_files

        all_machine_data.update(modified_machine_files)
        assert all_machine_data == self.read_components(
            self.save_load_data.machine_to_save_to, all_machine_components
        )

    @pytest.mark.parametrize("component", test_components)
    def test_save_single_file(self, component: str) -> None:
        """
        Tests saving a single file from a single component IOC_DATA to another machine.
        """
        # Set Source Dir to IOC_DATA
        self.source_dir = self.save_load_manager.CURRENTLY_USED_SETTINGS
        self.save_single_file(component)

    # Only testing pxm1 because we don't have 2 machines with mcdaq
    @pytest.mark.parametrize("component", test_components[:1])
    def test_save_single_file_from_machine(self, component: str) -> None:
        """
        Tests saving a single file from a single component from a machine to another
        machine.
        """
        # Set Source Dir to a machine
        self.source_dir = "mfg-01"
        self.save_single_file(component)

    def test_save_all_components_to_machine_with_no_autosave_folder(self):
        """
        Tests that the manager saves all the components in the machine to the selected
        machine without autosave folder.
        """
        self.source_dir = self.save_load_manager.CURRENTLY_USED_SETTINGS
        self.machine_to_save_to = "mx-4128"

        # Check the path doesn't exist
        machine_path = self.save_load_manager.get_machine_path(self.machine_to_save_to)
        if machine_path.exists():
            shutil.rmtree(machine_path)

        assert not machine_path.exists()

        self.save_all_components(check_all_component_data=False)
        # Check the machine path exists after the save
        assert machine_path.exists()

        modified_components = (
            self.save_load_manager.fetch_common_components_in_machine()
        )

        # Check that the only components that were saved in the machine are the
        # shared components
        new_components = [
            self.save_load_manager.ALL_COMPONENTS,
        ] + list(self.fetch_all_saved_components_in_machine(self.machine_to_save_to))
        new_components.sort()
        assert modified_components == new_components

    def load_components(self):
        """
        Loads the components from the source directory to the machine to save to and
        checks that the data is the copied correctly.
        """
        if self.selected_component == self.save_load_manager.ALL_COMPONENTS:
            components = self.save_load_manager.update_components()
            self.save_load_manager.set_all_component_save_files(components)
        else:
            components = [self.selected_component]

        source_data = self.read_components(
            self.source_dir,
            components,
            only_files_to_save=True,
        )
        all_components = self.fetch_all_saved_components_in_machine(
            self.machine_to_save_to
        )
        all_machine_data = self.read_components(self.machine_to_save_to, all_components)

        self.save_load_manager.load_components()

        new_data = self.read_components(
            self.machine_to_save_to, components, only_files_to_save=True
        )

        assert source_data == new_data
        for key, item in new_data.items():
            all_machine_data[key].update(item)

        actual_machine_data = self.read_components(
            self.machine_to_save_to, all_components
        )
        assert actual_machine_data == all_machine_data

    def test_load_all_components(self):
        # Set up variables
        self.machine_to_save_to = self.save_load_manager.CURRENTLY_USED_SETTINGS
        self.source_dir = self.machine_to_save_to
        self.selected_component = self.save_load_manager.ALL_COMPONENTS

        self.load_components()

    @pytest.mark.parametrize("component", test_components)
    def test_load_single_component(self, component: str):
        # Set up variables
        self.source_dir = self.machine_to_save_to
        self.machine_to_save_to = self.save_load_manager.CURRENTLY_USED_SETTINGS
        self.selected_component = component

        self.load_components()

    @pytest.mark.parametrize("component", test_components)
    def test_load_single_file(self, component: str) -> None:
        # Set up variables
        self.source_dir = self.machine_to_save_to
        self.machine_to_save_to = self.currently_used_settings
        self.selected_component = component
        self.files_to_save = {"auto_settings.sav"}

        self.load_components()

    def load_component_from_timestamp(self) -> None:
        # Check that the source and destination machines have the same data
        # before loading
        all_components = self.fetch_all_saved_components_in_machine(
            self.machine_to_save_to
        )
        all_machine_data = self.read_components(self.machine_to_save_to, all_components)

        timestamp = self.save_load_manager.construct_timestamp(self.selected_timestamp)
        source_data = self.read_component_in_machine(
            self.source_dir,
            self.selected_component,
            timestamp,
            only_files_to_save=True,
        )

        self.save_load_manager.load_components()
        new_data = self.read_component_in_machine(
            self.machine_to_save_to, self.selected_component, only_files_to_save=True
        )
        assert source_data == new_data

        # Check that the data in the machine is updated
        all_machine_data[self.selected_component].update(new_data)
        actual_machine_data = self.read_components(
            self.machine_to_save_to, all_components
        )
        assert actual_machine_data == all_machine_data

    @pytest.mark.parametrize("component, timestamp", test_components_with_timestamps)
    def test_load_component_from_timestamp(
        self, component: str, timestamp: str
    ) -> None:
        self.source_dir = self.currently_used_settings
        self.machine_to_save_to = self.currently_used_settings
        self.selected_component = component
        self.selected_timestamp = timestamp

        self.load_component_from_timestamp()

    @pytest.mark.parametrize("component, timestamp", test_components_with_timestamps)
    def test_load_single_file_from_timestamp(
        self, component: str, timestamp: str
    ) -> None:
        self.source_dir = self.currently_used_settings
        self.machine_to_save_to = self.currently_used_settings
        self.selected_component = component
        self.selected_timestamp = timestamp
        self.files_to_save = {"auto_settings.sav"}

        self.load_component_from_timestamp()

    def test_save_usb_setting(self) -> None:
        usb_path = (
            self.save_load_manager.get_machine_path(self.machine_to_save_to) / "usb"
        )

        self.save_load_manager.save_usb_settings()
        assert usb_path.exists()

        current_usb_files = [file.name for file in usb_path.iterdir()]
        usb_files = [file.name for file in self.constants.USB_FOLDER.iterdir()]

        assert current_usb_files == usb_files

    def test_save_network_settings(self) -> None:
        network_path = (
            self.save_load_manager.get_machine_path(self.machine_to_save_to)
            / "ip_address.txt"
        )

        with open(network_path, "w") as file:
            file.write("TEST")

        self.save_load_manager.save_network_settings()
        assert network_path.exists()

        ip_info = self.script_runner.get_ip_address()
        if ip_info:
            ip_text = network_path.read_text()
            assert ip_text != "TEST"
            assert ip_info == ip_text

    def test_save_os_version(self) -> None:
        os_version_path = (
            self.save_load_manager.get_machine_path(self.machine_to_save_to)
            / "os-release"
        )

        with open(os_version_path, "w") as file:
            file.write("TEST")

        self.save_load_manager.save_os_version()
        assert os_version_path.exists()

        os_info = Path("/etc/os-release").read_text()
        if os_info:
            os_text = os_version_path.read_text()
            assert os_text != "TEST"
            assert os_info == os_text

    @pytest.mark.parametrize(
        "autosave_line, expected_pv, expected_prefix",
        [
            ("DMC01:A.DVAL 0", "DMC01:A.DVAL", "DMC01"),
            ("SRC-AM02:DMC01:A.DVAL 0", "SRC-AM02:DMC01:A.DVAL", "SRC-AM02:DMC01"),
            ("#DMC01:A.DVAL Search Issued", "DMC01:A.DVAL", "DMC01"),
            (
                "! 5752 channel(s) not connected - or not all gets were successful",
                None,
                None,
            ),
            ("<END>", None, None),
            ("", None, None),
        ],
        ids=[
            "pv without hostname prefix",
            "pv with hostname prefix",
            "pv not found",
            "first line",
            "last line",
            "empty line",
        ],
    )
    def test_pv_and_prefix_is_extracted_correctly(
        self, autosave_line: str, expected_pv: str, expected_prefix: str
    ) -> None:
        (
            pv,
            prefix,
        ) = self.save_load_manager._extract_pv_and_prefix_from_autosave_line(
            autosave_line
        )
        assert pv == expected_pv
        assert prefix == expected_prefix

    def test_autosave_pvs_are_correct(self) -> None:
        self.source_dir = self.currently_used_settings
        component = "pxm1"
        actual_pvs = self.save_load_manager.get_sample_pv_for_each_db(component)

        expected_pvs = {
            "DMC01:A.DVAL",
            "DMC01:Prof1:Nelements",
            "DMC02:A.DVAL",
            "DMC02:Prof1:Nelements",
            "DMC03:A.DVAL",
            "DMC03:Prof1:Nelements",
            "pxm1:ES:Debug",
            "pxm1:m1.DVAL",
            "pxm1:scan1Menu:currName",
            "pxm1:scanProgress:hangWaitSec",
        }

        assert expected_pvs == actual_pvs

    @pytest.mark.parametrize(
        "component, save_file, pv, expected_value",
        [
            (
                _pv_component,
                _pv_save_file,
                _int_pv,
                "2",
            ),
            (
                _pv_component,
                _pv_save_file,
                _str_array_pv,
                "/opt/epics/synApps/support/areaDetector-R3-12-1/xspress3/"
                "hdfdefs/sigray_hdf5_layout.xml",
            ),
            (_pv_component, _pv_save_file, "NONEXISTENT:PV:NAME", None),
            (
                _pv_component,
                _non_existent_save_file,
                _int_pv,
                None,
            ),
            (
                _pv_component,
                _pv_save_file,
                _search_issued_pv,
                None,
            ),
        ],
        ids=[
            "int PV",
            "string array PV",
            "nonexistent PV",
            "nonexistent file",
            "search issued pv",
        ],
    )
    def test_read_pv_in_autosave(
        self,
        component: ComponentType,
        save_file: str,
        pv: str,
        expected_value: str | None,
    ) -> None:
        self.save_load_manager.source_dir = self.currently_used_settings
        current_value = self.save_load_manager.read_autosave_pv(
            component, save_file, pv
        )
        assert current_value == expected_value

    @pytest.mark.parametrize(
        "component, save_file, pv, new_value, pv_exists",
        [
            (_pv_component, _pv_save_file, _int_pv, "99", True),
            (
                _pv_component,
                _pv_save_file,
                _str_array_pv,
                "/opt/epics/test-directory",
                True,
            ),
            (_pv_component, _pv_save_file, "NONEXISTENT:PV:NAME", "", False),
            (_pv_component, _pv_save_file, _search_issued_pv, "15", True),
        ],
        ids=["int PV", "string array PV", "nonexistent PV", "search issued pv"],
    )
    def test_set_pv_in_autosave(
        self,
        component: ComponentType,
        save_file: str,
        pv: str,
        new_value: str,
        pv_exists: bool,
    ) -> None:
        self.save_load_manager.source_dir = self.currently_used_settings

        current_value = self.save_load_manager.read_autosave_pv(
            component, save_file, pv
        )
        assert current_value != new_value

        self.save_load_manager.set_autosave_pv(component, save_file, pv, new_value)
        updated_value = self.save_load_manager.read_autosave_pv(
            component, save_file, pv
        )
        assert (updated_value == new_value) if pv_exists else (updated_value is None)

    @pytest.mark.parametrize(
        "content, expected",
        [
            ('@array@ { "47" "111" "112" "116" }', "/opt"),
            ('@array@ { "invalid" }', ""),
            ("@array@ INVALID_FORMAT", ""),
        ],
        ids=["valid array", "invalid array content", "invalid array format"],
    )
    def test_converting_epics_array_to_string(
        self, content: str, expected: str
    ) -> None:
        result = self.save_load_manager.convert_epics_array_to_str(content)
        assert result == expected
