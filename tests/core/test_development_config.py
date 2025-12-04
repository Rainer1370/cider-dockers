#  Copyright (c) 2024. Sigray, Inc. All rights reserved.
#  This program is proprietary to Sigray, Inc. and its licensors and is protected by
#  applicable US and international intellectual property laws. This program uses third
#  party open source software. For more information, please view the included
#  LICENSE.md file or contact sales@sigray.com.

from pathlib import Path

import pytest

from cider.core.constants import PathConstants
from cider.core.development_config import DevelopmentConfig


class TestDevelopmentConfig:
    @pytest.fixture(autouse=True)
    def setup(self, constants: PathConstants) -> None:
        assert constants.DEVELOPMENT_CONFIG.is_file() is False
        self.config = DevelopmentConfig(constants)

    def test_default_config_has_a_feature_flags_section(self) -> None:
        sections = self.config.default_config.sections()
        assert "Feature Flags" in sections

    def test_load_config_with_nonexistent_file_does_not_crash(self) -> None:
        self.config.constants.DEVELOPMENT_CONFIG = Path("nonexistent_file")
        assert self.config.constants.DEVELOPMENT_CONFIG.is_file() is False
        _ = self.config.load_config()
        assert True

    def test_clone_default_config_file_if_config_file_does_not_exist(self) -> None:
        assert self.config.config.sections() == self.config.default_config.sections()

        for section in self.config.default_config.sections():
            for option in self.config.default_config.options(section):
                assert (
                    self.config.config[section][option]
                    == self.config.default_config[section][option]
                )

    def test_cloned_config_is_case_sensitive(self) -> None:
        options = self.config.config.options("Feature Flags")

        # By default, configparser makes all options lower case
        options_contain_capital_letter = False
        for option in options:
            if any(letter.isupper() for letter in option):
                options_contain_capital_letter = True

        assert options_contain_capital_letter

    def test_missing_config_section_gets_populated_by_default_values(self) -> None:
        self.config.default_config.add_section("New Section")
        self.config.update_config_with_default_values()

        for section in self.config.default_config.sections():
            assert section in self.config.config

    def test_missing_config_options_gets_populated_by_default_values(self) -> None:
        self.config.default_config["Feature Flags"]["New Option"] = "test"
        self.config.update_config_with_default_values()

        assert "New Option" in self.config.config["Feature Flags"]
        assert self.config.config["Feature Flags"]["New Option"] == "test"

        # Saving this in case we want a more robust test
        # for section in self.config.default_config.sections():
        #     assert self.config.default_config.items(section) == self.config.config.items(section) # noqa
        #     assert section in self.config.config

    def test_default_config_does_not_overwrite_existing_options(self) -> None:
        self.config.default_config["Feature Flags"]["New Option"] = "test"
        self.config.update_config_with_default_values()
        self.config.default_config["Feature Flags"]["New Option"] = "new default"
        self.config.update_config_with_default_values()
        assert self.config.config["Feature Flags"]["New Option"] == "test"

    def test_is_feature_flag_on_returns_the_correct_the_value(self) -> None:
        section = "Feature Flags"
        self.config.config[section]["TrueOption"] = "True"
        self.config.config[section]["FalseOption"] = "False"

        assert self.config.is_feature_flag_on("TrueOption") is True
        assert self.config.is_feature_flag_on("FalseOption") is False
        assert self.config.is_feature_flag_on("NullOption") is None
