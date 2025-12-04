import copy
import shutil
from pathlib import Path
from typing import Any

from cider.core.constants import PathConstants


def copy_test_files(
    source_paths: Path | list[Path],
    destination_path: Path,
    relative_to: Path | None = None,
) -> None:
    """
    Copy files from src to dst, creating the destination directory if it doesn't exist.
    :param source_paths: Path or list of Paths to copy from.
    :param destination_path: Path to copy to.
    :param relative_to: Path to use as the base for relative paths used when trying to
     copy a certain file structure out of the source path.
    """
    if isinstance(source_paths, Path):
        source_paths = [source_paths]

    for source_path in source_paths:
        if relative_to is None:
            relative_path = source_path.name
        else:
            relative_path = source_path.relative_to(relative_to)

        full_destination_path = destination_path / relative_path

        full_destination_path.parent.mkdir(parents=True, exist_ok=True)
        if source_path.is_dir():
            shutil.copytree(
                source_path,
                full_destination_path,
                symlinks=False,
                ignore_dangling_symlinks=True,
            )
        else:
            shutil.copy(source_path, full_destination_path)


def create_test_paths(root_path: Path) -> PathConstants:
    constants = PathConstants()
    default_constants = copy.deepcopy(constants)

    # Create a temporary settings folder
    temp_dir = root_path / "settings"
    shutil.copytree(
        default_constants.SETTINGS_FOLDER,
        temp_dir,
        symlinks=True,
        ignore_dangling_symlinks=True,
        ignore=shutil.ignore_patterns("common"),
    )
    constants.SETTINGS_FOLDER = temp_dir.absolute()
    constants.MACHINE_SETTINGS_FOLDER = (
        constants.SETTINGS_FOLDER / default_constants.MACHINE_SETTINGS_FOLDER.name
    )

    temp_components = root_path / "components"

    dockerfiles = default_constants.COMPONENTS_FOLDER.rglob("Dockerfile.*")
    copy_test_files(dockerfiles, temp_components, default_constants.COMPONENTS_FOLDER)

    component_compose = default_constants.COMPONENTS_FOLDER.rglob("*.yml")
    copy_test_files(
        component_compose, temp_components, default_constants.COMPONENTS_FOLDER
    )

    service_files = default_constants.COMPONENTS_FOLDER.rglob("*.sh")
    copy_test_files(service_files, temp_components, default_constants.COMPONENTS_FOLDER)

    constants.COMPONENTS_FOLDER = temp_components

    # Create a temporary path for the development config
    config_path = default_constants.DEVELOPMENT_CONFIG
    constants.DEVELOPMENT_CONFIG = root_path / config_path.name

    return constants


def compare_dicts(
    dict1: dict[Any, Any], dict2: dict[Any, Any], num_recursions: int = 0
) -> dict[Any, Any] | None:
    """
    Compare two dictionaries for equality asymmetrically.
    :param dict1: The dictionary to compare against
    :param dict2: The other dictionary to compare with
    :param num_recursions: The number of recursions to allow when comparing
        nested dictionaries. By default, it will only compare the top level
        key-value pairs.
    :return: A dictionary containing key-value pairs that (1) are in dict1 but not
        dict2 (2) have differing values between the two dicts. When recursing,
        this returns None if the recursion limit is reached.
    """
    if num_recursions < 0:
        return None

    differences = {}
    for key, value in dict1.items():
        if key not in dict2:
            differences[key] = value
            continue

        if value != dict2[key]:
            if isinstance(value, dict):
                difference_dict = compare_dicts(value, dict2[key], num_recursions - 1)
                if difference_dict:
                    value = difference_dict

            differences[key] = value

    return differences
