from pathlib import Path

from cider.core.version_constants.version_constants_1_0_0 import VersionConstants_1_0_0


class VersionConstants_1_1_2(VersionConstants_1_0_0):
    """
    Version constants for Cider version 1.1.2.

    There are no changes from version 1.0.0 in terms of file structure.
    Hence, this class inherits directly from VersionConstants_1_0_0.
    """

    def __init__(self, root_path: Path):
        super().__init__(root_path)
