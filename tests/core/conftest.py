import pytest

from cider.core.constants import PathConstants
from cider.core.utils.test_utils import create_test_paths

test_machine = "mx-4127"


@pytest.fixture()
def constants(tmp_path) -> PathConstants:
    constants = create_test_paths(tmp_path)
    return constants
