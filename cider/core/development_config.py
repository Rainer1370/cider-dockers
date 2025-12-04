import copy
from configparser import ConfigParser

from cider.core.constants import BasePathConstants, PathConstants


class DevelopmentConfig:
    """
    Class for managing the config file for development settings like feature flags.
    """

    TEMPLATE = {"Feature Flags": {"DEV_MODE": False}}

    def __init__(self, constants: BasePathConstants | PathConstants) -> None:
        self.constants = constants

        self.default_config = self._get_default_config()
        self.config = self.load_config()
        self.update_config_with_default_values()

    def _get_default_config(self) -> ConfigParser:
        default_config = self._generate_configured_config()

        default_config.read_dict(self.TEMPLATE)
        return default_config

    def _generate_configured_config(self) -> ConfigParser:
        config = ConfigParser()
        # Ignore case-sensitivity
        config.optionxform = str

        return config

    def load_config(self) -> ConfigParser:
        """
        Create the config object by reading in the current config file. This will
        contain the configuration that will actually be used by the application.

        If the file does not exist, use the default values.
        :return: The development configuration as an object.
        """
        if self.constants.DEVELOPMENT_CONFIG.exists():
            config = self._generate_configured_config()
            config.read(self.constants.DEVELOPMENT_CONFIG)
        else:
            config = copy.deepcopy(self.default_config)

        return config

    def update_config_with_default_values(self) -> None:
        """
        Update the config file with the default values if they do not exist.
        """

        for section in self.default_config.sections():
            if self.config.has_section(section) is False:
                self.config.add_section(section)

            for option, value in self.default_config.items(section):
                if self.config.has_option(section, option) is False:
                    self.config[section][option] = value

        # Write the new config to the file
        with open(self.constants.DEVELOPMENT_CONFIG, "w") as f:
            self.config.write(f)

    def is_feature_flag_on(self, flag: str) -> bool:
        """
        Return True if the feature flag is on, False otherwise.
        :param flag: The feature flag to check. It should match the key in the
            config file.
        :return: True if the feature should be shown. False otherwise.
        """
        return self.config["Feature Flags"].getboolean(flag)


class FeatureFlags:
    """
    Interface for the available feature flags that provides methods and choices for
    each flag. This allows us to consolidate all the decision logic into this class,
    instead of having it spread across all the decision points.

    Source: De-coupling decision points from decision logic
    https://martinfowler.com/articles/feature-toggles.html

    """

    def __init__(self, development_config: DevelopmentConfig) -> None:
        self.development_config = development_config

    @property
    def is_dev_mode(self) -> bool:
        """
        Check if the dev mode feature flag is enabled.
        :return: True if the feature is enabled, False otherwise.
        """
        return self.development_config.is_feature_flag_on("DEV_MODE")
