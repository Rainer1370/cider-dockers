import json
import logging
import re
from collections import defaultdict
from copy import deepcopy
from dataclasses import InitVar, dataclass, field
from pathlib import Path
from typing import ClassVar, DefaultDict, OrderedDict, Self

from adl2pydm.adl_parser import Geometry, MedmMainWidget, MedmRelatedDisplayWidget

from cider.core.constants import ComponentType

logger = logging.getLogger(__name__)


@dataclass
class MedmFile:
    """
    Class to represent a single medm file and parameters needed to run it.
    """

    file: str
    args: list[str]
    x: int | None = None
    y: int | None = None

    def generate_start_command(self) -> str:
        """
        Generate the command to start the medm file.
        :return: The bash command for starting this medm file.
        """
        command = "medm -x -attach -macro "

        if self.x and self.y:
            command += f"-dg +{self.x}+self.{self.y} "

        args = ", ".join(self.args)
        command += f'"{args}" {self.file} &\n'
        return command

    def __eq__(self, other: Self | str) -> bool:
        if isinstance(other, str):
            return self.file == other

        return super().__eq__(other)


@dataclass(kw_only=True)
class MedmComponent:
    """
    Class to represent a component's medm files and the parameters needed
    to execute them.

    Attributes:
        type: The component's main docker service name. For example, shadobox.
        file_or_files: A list of medm files or a single medm file. When it's a
            list, the first file will be used in the detector dropdown if it's a
            detector. Otherwise, the files are used in the start script.
        files: The list of medm files.
    """

    type: ComponentType
    file_or_files: InitVar[list[MedmFile] | MedmFile]
    files: list[MedmFile] = field(init=False)

    def __post_init__(self, file_or_files: list[MedmFile] | MedmFile) -> None:
        self.files = (
            file_or_files if isinstance(file_or_files, list) else [file_or_files]
        )

    def generate_start_commands(self) -> str:
        """
        Generate the command to start the medm file.
        :return: The bash commands for starting each medm file.
        """
        commands = [file.generate_start_command() for file in self.files]
        return "".join(commands)


@dataclass
class MedmDropdownItem(MedmComponent):
    """
    A class to represent a dropdown item in MEDM.

    Attributes:
        label: The label of the dropdown item. If None, it will be set to the
            component's string representation.
        index: The index of the dropdown item in the MEDM file. This is used to
            determine where to insert the item in the dropdown.
    """

    label: str | None = None
    index: int = 0

    def __post_init__(self, file_or_files: list[MedmFile] | MedmFile) -> None:
        super().__post_init__(file_or_files)
        if self.label is None and self.type is not None:
            self.label = self.type.value.capitalize()

        assert len(self.files) == 1, "Dropdown items should only have one file."

    @property
    def file(self) -> str:
        return self.files[0].file

    @property
    def args(self) -> list[str]:
        return self.files[0].args

    def generate_dict(self, include_index: bool = False) -> dict[str, str | list[str]]:
        """
        Generate a dictionary representation of the dropdown item in medm.
        :return: A dictionary with the dropdown item in medm format.
        """
        args_line = ", ".join(self.args)
        json_dict = OrderedDict(
            {
                "label": self.label,
                "name": self.file,
                "args": args_line,
            }
        )

        if include_index:
            json_dict = OrderedDict(
                {
                    self.get_key(self.index): json_dict,
                }
            )

        return json_dict

    @staticmethod
    def get_key(index: int) -> str:
        """
        Get the key used to denote a dropdown item in MEDM.
        :param index: The index of the detector in the MEDM dropdown.
        :return: The dropdown item key.
        """
        return f"display[{index}]"


@dataclass
class SharedAdlFile:
    """
    Helper class for MEDM .adl files that are used by more than one component.
    """

    filename: str
    default_component: ComponentType
    components: set[ComponentType] = field(default_factory=set)

    def add_component(self, component: ComponentType) -> None:
        if component is self.default_component:
            return

        self.components.add(component)


@dataclass
class MedmPrototypes:
    """
    Holds the prototypes (constants) for all the components we can add to medm.
    Basically stores the hard-coded MEDM data.
    """

    COMPONENT_TO_DEFAULT_COMPONENT: ClassVar[dict[ComponentType, ComponentType]] = {
        ComponentType.APX1: ComponentType.PXM1,
        ComponentType.PXM1: ComponentType.PXM1,
        ComponentType.XRF1: ComponentType.PXM1,
    }
    MOTION_COMPONENTS: ClassVar[set[ComponentType]] = {
        ComponentType.APX1,
        ComponentType.PXM1,
        ComponentType.XRF1,
    }

    @property
    def default_components(self) -> set[ComponentType]:
        return set(self.COMPONENT_TO_DEFAULT_COMPONENT.values())

    @property
    def non_default_components(self) -> set[ComponentType]:
        components_with_defaults = set(self.COMPONENT_TO_DEFAULT_COMPONENT.keys())
        non_default_components = components_with_defaults.difference(
            self.default_components
        )
        return non_default_components

    component_list = [
        MedmDropdownItem(
            type=ComponentType.ANDOR,
            file_or_files=MedmFile("Andor.adl", ["P=ANDOR1:", "R=cam1:"]),
        ),
        MedmDropdownItem(
            type=ComponentType.BASLER,
            file_or_files=MedmFile(
                "ADAravis.adl", ["P=BASLER1:", "R=cam1:", "C=Basler"]
            ),
        ),
        MedmDropdownItem(
            type=ComponentType.EIGER,
            file_or_files=MedmFile("eiger2Detector.adl", ["P=EIG1:", "R=cam1:"]),
        ),
        MedmDropdownItem(
            type=ComponentType.FLIR,
            file_or_files=MedmFile(
                "ADSpinnaker.adl", ["P=FLIR1:", "R=cam1:", "C=Flir"]
            ),
        ),
        MedmComponent(
            type=ComponentType.LABJACK,
            file_or_files=MedmFile("Labjack_T7.adl", ["P=LABJACK:"]),
        ),
        MedmDropdownItem(
            type=ComponentType.MANTA_ALIGN,
            file_or_files=MedmFile("ADVimba.adl", ["P=MANTA1:", "R=cam1:"]),
            label="Manta",
        ),
        MedmDropdownItem(
            type=ComponentType.MANTA_SAFETY,
            file_or_files=MedmFile("ADVimba.adl", ["P=MANTA1:", "R=cam1:"]),
            label="Manta Safety",
        ),
        MedmComponent(
            type=ComponentType.MCDAQ,
            file_or_files=[
                MedmFile(
                    "mcdaq/E1608_module.adl",
                    [
                        "P=${HOSTSHORT}:E1608:",
                        "Ai=Ai",
                        "Ao=Ao",
                        "Bd=Bd",
                        "Bo=Bo",
                        "Ct=Counter",
                        "Li=Li",
                        "Lo=Lo",
                        "Tg=Trig",
                        "Wd=WaveDig",
                    ],
                ),
                MedmFile(
                    "mcdaq/ETC_module.adl",
                    [
                        "P=${HOSTSHORT}:ETC:",
                        "Bd=Bd",
                        "Bi=Bi",
                        "Bo=Bo",
                        "Ct=Counter",
                        "Li=Li",
                        "Lo=Lo",
                        "Ti=Ti",
                    ],
                ),
            ],
        ),
        MedmComponent(
            type=ComponentType.MEER_TCP,
            file_or_files=MedmFile(
                "meer_overview.adl",
                ["MR=$HOSTSHORT:MEER:meer0:", "CHANNEL1=Source", "CHANNEL2=SourceZ"],
            ),
        ),
        MedmDropdownItem(
            type=ComponentType.PHOTONIC,
            file_or_files=MedmFile(
                "ADAravis.adl", ["P=PHOTONIC1:", "R=cam1:", "C=Photonic"]
            ),
        ),
        MedmComponent(
            type=ComponentType.PLC,
            file_or_files=MedmFile("plc/plc.adl", ["P=AX-1530:PLC:"]),
        ),
        MedmDropdownItem(
            type=ComponentType.QD,
            file_or_files=MedmFile(
                "xspress3_4chan.adl", ["P=XSPRESS3-EXAMPLE", "R=det1:", "CHAN=1"]
            ),
        ),
        MedmDropdownItem(
            type=ComponentType.SHADOBOX,
            file_or_files=MedmFile(
                "Teledyne.adl", ["P=TELE1:", "R=cam1:", "ROI=ROI1:"]
            ),
            label="Teledyne ShadoBox",
        ),
        MedmDropdownItem(
            type=ComponentType.TUCSEN,
            file_or_files=MedmFile("Tucsen.adl", ["P=TUCSEN1:", "R=cam1:"]),
        ),
        MedmDropdownItem(
            type=ComponentType.XIMEA,
            file_or_files=MedmFile("Ximea.adl", ["P=RD0001:", "R=cam1:", "C=Ximea"]),
        ),
    ]

    components: dict[ComponentType:MedmComponent] = field(init=False)
    label_to_component_type: dict[str, ComponentType] = field(init=False)
    file_to_component_type: dict[str, ComponentType] = field(default_factory=dict)
    shared_files: dict[str, SharedAdlFile] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Add motion components
        for component_type in self.MOTION_COMPONENTS:
            has_z_detector = component_type == ComponentType.PXM1

            prototype = self._get_motion_component(component_type.value, has_z_detector)
            prototype.type = component_type
            self.component_list.append(prototype)

        # Computed dictionaries
        self.components = {
            component.type: component for component in self.component_list
        }

        # Add meer-usb, which is a duplicate of meer-tcp
        self.components[ComponentType.MEER_USB] = self.components[
            ComponentType.MEER_TCP
        ]

        self.label_to_component_type = {
            component.label: component.type
            for component in self.component_list
            if isinstance(component, MedmDropdownItem)
        }

        for component in self.component_list:
            # The file dict only applies to the start script, not the dropdown items
            if isinstance(component, MedmDropdownItem):
                continue

            for fileData in component.files:
                # Shared files should be tracked and set to their default components,
                # so we know what to remove later if there are multiples in the same
                # category
                component_type = component.type

                if fileData.file in self.file_to_component_type:
                    existing_component = self.file_to_component_type[fileData.file]

                    assert (
                        component.type in self.COMPONENT_TO_DEFAULT_COMPONENT
                    ), f"{component.type} is missing a default component."
                    default_component = self.COMPONENT_TO_DEFAULT_COMPONENT[
                        component.type
                    ]

                    if fileData.file not in self.shared_files:
                        self.shared_files[fileData.file] = SharedAdlFile(
                            fileData.file, default_component
                        )

                    self.shared_files[fileData.file].add_component(existing_component)
                    self.shared_files[fileData.file].add_component(component.type)

                    component_type = default_component

                self.file_to_component_type[fileData.file] = component_type

    @staticmethod
    def _get_z_detector_file() -> MedmFile:
        motorx_macros = ["P=zd:", "M=m1"]

        return MedmFile("motorx.adl", motorx_macros)

    def _get_motion_component(
        self, ioc_prefix: str, add_z_detector: bool = False
    ) -> MedmComponent:
        """
        Get the protoytpe for a motion component.
        :param ioc_prefix: The IOC prefix for the motion component. Example prefixes
            are pxm1, apx1, and xrf1.
        :return: The motion component prototype.
        """
        files = []
        num_galils = 4
        for i in range(1, num_galils + 1):
            dmc = f"DMC0{i}"
            motor8_macros = [
                "M1=A",
                "M2=B",
                "M3=C",
                "M4=D",
                "M5=E",
                "M6=F",
                "M7=G",
                "M8=H",
            ]
            motor_args = [f"P={dmc}:"] + motor8_macros
            motor_file = MedmFile("motor8x.adl", motor_args)
            files.append(motor_file)

            galil_macros = (
                "M1=A,M2=B,M3=C,M4=D,M5=E,M6=F,M7=G,M8=H,M9=I,M10=J,M11=K,"
                "M12=L,M13=M,M14=N,M15=O,M16=P"
            ).split(",")
            galil_args = ["R=Galil", f"DMC={dmc}", f"IOC={ioc_prefix}:"] + galil_macros
            galil_file = MedmFile("galil_dmc_ctrl.adl", galil_args)
            files.append(galil_file)

        if add_z_detector:
            files.append(self._get_z_detector_file())

        motion_component = MedmComponent(
            type=self.COMPONENT_TO_DEFAULT_COMPONENT[ComponentType.PXM1],
            file_or_files=files,
        )

        return motion_component

    def create(
        self,
        component_type: ComponentType | None,
        index: int | None = None,
        label: str | None = None,
        medm_files: list[MedmFile] | None = None,
    ) -> MedmComponent:
        """
        Create the medm data for the given component name.
        :param component_type: The component to create.
        :param index: The index in the medm's detector dropdown list, if applicable.
        :param label: The label of the component to create, only used when creating a
            generic component.
        :param medm_files: The medm file or files to use for a generic component or
            multiple of the same detector.
        :return: A DetectorMedmData object with the given name.
        """
        if component_type in self.components:
            component = deepcopy(self.components[component_type])

            if medm_files:
                component.files = medm_files

        else:
            logger.warning(
                f"Component {component_type} not found in prototypes. "
                f"Creating a generic component."
            )
            if medm_files is None:
                component = MedmComponent(type=component_type, file_or_files=[])
            else:
                # This happens when there are multiple of the same detector since they
                # have different macros, or an unknown detector.
                component = MedmDropdownItem(
                    type=component_type, file_or_files=medm_files
                )

        if index:
            component.index = index

        if label:
            component.label = label

        return component

    def create_from_file(self, file_name: str) -> MedmComponent | None:
        """
        Create the medm data for the given file name.
        :param file_name: The adl file that corresponds to a specific component.
        :return: A MedmData object that uses that file name.
        """
        if file_name in self.file_to_component_type:
            component_type = self.file_to_component_type[file_name]
            return self.create(component_type)
        else:
            logger.error(f"File {file_name} is not connected to any medm component.")
            return None


class MedmIO:
    """
    A class to handle adding and removing components to medm.
    """

    MAIN_WINDOW_FILES = {"Laminography", "Prisma"}

    def __init__(self) -> None:
        self.screen: MedmMainWidget | None = None
        self.dropdown_detectors: DefaultDict[
            ComponentType | str, list[MedmDropdownItem]
        ] = defaultdict(list)
        self.components_in_start_script: dict[ComponentType, MedmComponent] = {}
        self.template = MedmPrototypes()

        self.main_adl_file: Path | None = None
        self.start_script: Path | None = None
        self.num_lines_per_detector = -1

    @property
    def num_detectors(self) -> int:
        return sum(
            len(detector_list) for detector_list in self.dropdown_detectors.values()
        )

    @property
    def all_components(self) -> list[MedmComponent]:
        all_components: list[MedmComponent] = []
        for detector_list in self.dropdown_detectors.values():
            all_components.extend(detector_list)

        start_components = list(self.components_in_start_script.values())
        all_components.extend(start_components)

        return all_components

    def load(self, medm_variation_folder: Path) -> bool:
        """
        Load the MEDM file and parse it.
        :param medm_variation_folder: A machine's MEDM folder.
        :return: True if the MEDM file was loaded successfully, False otherwise.
        """
        # Reset main adl file and start script so when loading a new folder, it doesn't
        # keep the old one if there isn't a main window in the new folder
        self.main_adl_file = None

        if medm_variation_folder.is_file():
            logger.error("MEDM variation folder should be a directory.")
            return False

        self.start_script = medm_variation_folder / "start_medm_screens.sh"
        if not self.start_script.exists():
            return False

        self.components_in_start_script = self._get_components_from_start_script()

        adl_files = list(medm_variation_folder.rglob("*.adl"))
        for file in adl_files:
            if file.stem in self.MAIN_WINDOW_FILES:
                self.main_adl_file = file
                break

        if not self.main_adl_file:
            logger.warning("No main MEDM file found in the variation folder.")
            return True

        # Reset the widget if loading in another file
        self.screen = MedmMainWidget()
        buf = self.screen.getAdlLines(self.main_adl_file)
        self.screen.parseAdlBuffer(buf)

        widget = self._get_detector_widget()
        if not widget:
            raise ValueError("Detector widget not found in MEDM file.")

        self.dropdown_detectors = self._get_detectors_from_dropdown(widget)
        self.num_lines_per_detector = len(widget.displays[0].keys())

        return True

    def reload(self) -> None:
        """
        Reload the MEDM folder. Mainly used for testing that the files actually updated.
        """
        self.load(self.start_script.parent)

    def _get_detectors_from_dropdown(
        self, widget: MedmRelatedDisplayWidget
    ) -> DefaultDict[ComponentType | str, list[MedmDropdownItem]]:
        """
        Get the detectors from detector widget's dropdown.
        :param widget: The MEDM widget that contains the dropdown.
        :return: Ordered dict of the detectors in the dropdown.
        """
        detectors = defaultdict(list)

        detector_dicts = widget.displays
        for index, detector in enumerate(detector_dicts):
            label = detector["label"]
            adl_file = detector["name"]
            args = detector.get("args", [])
            if isinstance(args, str):
                args = args.split(", ")

            component_type = self.template.label_to_component_type.get(label)
            medm_file = None

            is_duplicated_detector = component_type in detectors
            if component_type is None or is_duplicated_detector:
                medm_file = [MedmFile(adl_file, args)]

            detector_template = self.template.create(
                component_type, index, label, medm_file
            )

            key = component_type or label
            detectors[key].append(detector_template)

        return detectors

    def _get_detector_widget(self) -> MedmRelatedDisplayWidget | None:
        """
        Get the detector widget from the main MEDM window.
        :return: The MEDM widget that contains the detectors.
        """
        for widget in self.screen.widgets:
            if widget.title == "-Detectors":
                return widget

        return None

    def _get_components_from_start_script(self) -> dict[ComponentType, MedmComponent]:
        """
        Get the components in the MEDM script script.
        :return: A dictionary of components in the start script.
        """
        components = {}
        COMMENT_SYMBOL = "#"
        with open(self.start_script, "r") as f:
            for line in f.readlines():
                if line.startswith(COMMENT_SYMBOL):
                    continue

                adl_file_name_pattern = r"\b[\w\-]+\.adl"
                files = re.findall(adl_file_name_pattern, line)
                if len(files) == 0:
                    continue

                component = self.template.create_from_file(files[0])
                if component:
                    components[component.type] = component

        self.remove_extra_default_components(components)

        return components

    def remove_extra_default_components(
        self, components: dict[ComponentType, MedmComponent]
    ) -> set[ComponentType]:
        """
        If a component and its default component are both in the MEDM start script,
        remove the default one. This prevents shared files from adding incorrect
        components to the start script.

        Some files are shared between multiple components. For example, the
        motion components share galil_dmc_ctrl.adl. As a result, the components
        list will think it has two motion components, the default one and the
        actual one. The default one should be removed.
        :param components: The components in the start script.
        :return: The set of files that have been processed.
        """

        component_types = set(components.keys())
        non_default_components_in_file = (
            self.template.non_default_components.intersection(component_types)
        )

        removed_components = set()
        for component_type in non_default_components_in_file:
            default_component = self.template.COMPONENT_TO_DEFAULT_COMPONENT[
                component_type
            ]
            components.pop(default_component, None)
            removed_components.add(default_component)

        return removed_components

    def sort_detectors_by_index(self) -> list[MedmDropdownItem]:
        """
        Sort the detectors in the dropdown by their index.
        :return: A list of all detectors sorted by their index.
        """
        detectors = []
        for detector_list in self.dropdown_detectors.values():
            detectors.extend(detector_list)

        return sorted(detectors, key=lambda d: d.index)

    def generate_all_detector_string(
        self, include_outer_brackets: bool | None = None
    ) -> str:
        """
        Generate the medm representation of the detector dropdown. It should contain
        all our detectors in it.
        :param include_outer_brackets: True if you want to include the outer brackets.
        :return: The MEDM string representation of the detector dropdown.
        """
        all_detector_dict = {}
        index = 0

        sorted_detectors = self.sort_detectors_by_index()
        for detector in sorted_detectors:
            key = detector.get_key(index)
            all_detector_dict[key] = detector.generate_dict()
            index += 1

        detector_string = self._convert_dict_to_medm(
            all_detector_dict, include_outer_brackets
        )
        return detector_string

    def _convert_dict_to_medm(
        self, medm_dict: dict, include_outer_brackets: bool = False
    ) -> str:
        """
        Convert a dictionary to a MEDM string format.
        :param medm_dict: Dictionary of data we want to convert to MEDM format.
        :param include_outer_brackets: True if you want to include the outer brackets
            (e.g. when converting an entire file). If you're converting a section
            to insert into an existing file, you should not include the outer brackets.
        :return: The MEDM string representation of the dictionary.
        """
        # Convert to string
        json_str = json.dumps(medm_dict, indent="\t") + "\n"

        # Remove quotes from keys
        json_str = re.sub(r"\"(.*)\":", r"\1:", json_str)

        # Replace colons with spaces for parent
        json_str = re.sub(r": {", " {", json_str)

        # Replace colons with equals for children
        json_str = re.sub(r": ", "=", json_str)

        # Remove commas from the end of lines
        json_str = re.sub(r",\n", "\n", json_str)

        if not include_outer_brackets:
            json_str = json_str[2:-2]

        return json_str

    @staticmethod
    def should_ignore_component(name: str) -> bool:
        """
        Determines whether the named component should be ignored by MedmIO because
        it name does not have a matching ComponentType.
        :param name: Name of the component
        :return: True if the component should be ignored. False if it can be handled
            by MedmIO.
        """
        suffixes_to_ignore = {"base", "iocs"}
        suffix = name.split("-")[-1]
        if suffix in suffixes_to_ignore:
            return True

        additional_components_to_ignore = {
            "basler2",
            "epics",
            "imagej",
            "meer",
            "aravis-base-ubuntu-22",
        }
        if name in additional_components_to_ignore:
            return True

        return False

    def add_component(self, component_type: ComponentType) -> None:
        """
        Add a component to the MEDM file. If it has a main window, add it to its
        detector dropdown. Otherwise, add it to the start script.
        :param component_type: The component we want to add.
        """
        if component_type == ComponentType.MEDM:
            return
        elif self.main_adl_file is None:
            self._add_to_start_script(component_type)
        else:
            self._add_to_detector_dropdown(component_type)

    def remove_component(self, component_type: ComponentType) -> None:
        """
        Remove a component from medm. If it has a main window, remove it from
        its detector dropdown. Otherwise, remove it from the start script.
        :param component_type: The component we want to remove.
        """
        if component_type in self.components_in_start_script:
            self._remove_from_start_script(component_type)
        elif component_type in self.dropdown_detectors:
            self._remove_from_detector_dropdown(component_type)
        else:
            logger.error(f"Component {component_type} is not in MEDM.")
            return

    def _add_to_detector_dropdown(self, detector_type: ComponentType) -> None:
        """
        Add a detector to the MEDM file's detector dropdown..
        :param detector_type: The detector we want to add.
        """
        if detector_type in self.dropdown_detectors:
            logger.error("Detector already exists in the MEDM file.")
            return

        # Only add valid detectors to the dropdown
        detector = self.template.create(detector_type, self.num_detectors)
        if not isinstance(detector, MedmDropdownItem):
            self._add_to_start_script(detector_type)
            return

        detector_dict = detector.generate_dict(True)

        widget = self._get_detector_widget()
        last_display_line = self._get_last_line_of_detector_displays(widget)

        detector_string = self._convert_dict_to_medm(detector_dict)
        with open(self.main_adl_file, "r+") as f:
            lines = f.readlines()
            f.seek(0)

            for line in lines[:last_display_line]:
                f.write(line)

            f.write(detector_string)
            for line in lines[last_display_line:]:
                f.write(line)

        self.dropdown_detectors[detector_type].append(detector)

    def _get_last_line_of_detector_displays(
        self, detector_widget: MedmRelatedDisplayWidget
    ) -> int:
        """
        Get the last line number of the detector displays in the MEDM file.
        :param detector_widget: MEDM widget containing the detector displays.
        :return: The last line number of the detector displays
            (e.g. its closing bracket)
        """
        num_lines_for_enclosed_brackets = 2
        num_lines_per_detector = self.num_lines_per_detector + 2
        num_lines_for_geometry = len(Geometry._fields) + num_lines_for_enclosed_brackets
        last_display_line = (
            detector_widget.line_offset
            + self.num_detectors * num_lines_per_detector
            + num_lines_for_geometry
        )
        return last_display_line

    def _update_detector_indexes(self) -> None:
        """
        Update the indexes of all detectors in the dropdown to match their order.
        This should only be used when removing a detector, and the indexes will change
        for all detectors.
        """
        sorted_detectors = self.sort_detectors_by_index()

        for index, detector in enumerate(sorted_detectors):
            detector.index = index

    def _remove_from_detector_dropdown(self, detector_type: ComponentType) -> None:
        """
        Remove a detector from the MEDM file.
        :param detector_type: The detector we want to remove.
        """
        if not self.main_adl_file:
            return

        # Make the file match our format in terms of spaces for replace to work
        contents = self.main_adl_file.read_text()
        contents = self.add_space_after_comma(contents)

        four_spaces = " " * 4

        # On the off chance that the file had spaces instead of tabs
        contents = contents.replace(four_spaces, "\t")

        all_detector_string = self.generate_all_detector_string(False)
        all_detector_string = all_detector_string.replace(four_spaces, "\t")

        # Remove the detector from our dict
        self.dropdown_detectors.pop(detector_type)

        # Update indices
        self._update_detector_indexes()

        new_all_detector_string = self.generate_all_detector_string(False)
        contents = contents.replace(all_detector_string, new_all_detector_string)

        self.main_adl_file.write_text(contents)

    @staticmethod
    def add_space_after_comma(string_with_commas: str) -> str:
        """
        Add a space after each comma in the MEDM string if it does not have one.
        For example, "a,b,c" becomes "a, b, c".

        :param string_with_commas: A string with commas that we want to modify.
        :return: The modified MEDM string with spaces after commas.
        """
        return re.sub(r",(\S)", r", \1", string_with_commas)

    def _create_start_script_if_missing(self) -> None:
        """
        Create the start script if it does not exist.
        """
        script_shebang = "#!/bin/bash\n\n"
        if not self.start_script.exists():
            self.start_script.parent.mkdir(parents=True, exist_ok=True)
            self.start_script.write_text(script_shebang)

    def _add_to_start_script(self, component_type: ComponentType) -> None:
        """
        Add a component to the start script.
        :param component_type: Name of the component to add.
        """
        if component_type in self.components_in_start_script:
            logger.error("Component already exists in the start script.")
            return

        component = self.template.create(component_type)
        self._create_start_script_if_missing()

        if component.files:
            with open(self.start_script, "a") as f:
                line = component.generate_start_commands()
                f.write(line)

        self.components_in_start_script[component_type] = component

    def _remove_from_start_script(self, component_type: ComponentType) -> None:
        """
        Remove a component from the start script.
        :param component_type: Component to remove from the start script.
        """
        component = self.template.create(component_type)
        contents = self.start_script.read_text()

        for file in component.files:
            contents = contents.replace(file.generate_start_command(), "")

        self.start_script.write_text(contents)
        del self.components_in_start_script[component_type]

    def get_detector_dropdown_items_string_from_file(self) -> str:
        """
        Get the portion of the detector dropdown items containing only the
        display[index] definitions from the main MEDM file.
        :return: The MEDM string representation of the detector dropdown displays.
        """
        if not self.main_adl_file:
            raise ValueError("Main MEDM file is not set.")

        num_lines_in_object = 6

        detector_widget = self._get_detector_widget()
        first_display_line = detector_widget.line_offset + num_lines_in_object
        num_lines_per_display = self.num_lines_per_detector + 2
        num_lines_for_items = self.num_detectors * num_lines_per_display
        last_display_line = first_display_line + num_lines_for_items

        # Get the display lines from the file
        contents = self.main_adl_file.read_text()
        contents_array = contents.split("\n")
        display_array = contents_array[first_display_line:last_display_line]
        display_string = "\n".join(display_array)
        display_string = self.add_space_after_comma(display_string)

        return display_string


if __name__ == "__main__":
    parser = MedmIO()
    folder = Path("../../components/medm/mx-4127")
    parser.load(folder)
