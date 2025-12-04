import datetime
import subprocess

from cider.core.constants import PathConstants


class VersionModel:
    def __init__(self, constants: PathConstants):
        self.constants = constants
        self.logo_path = constants.ICONS_FOLDER / "splashscreen_Cider.png"
        self.version = self.get_version()
        self.copyright_text = f"Copyright © 2013-{self.get_year()} Sigray, Inc."

    @staticmethod
    def get_version() -> str:
        """
        Gets the version via calling 'git' commands.
        :return: The version of the software. Usually in the format 'x.y.z.0'
        """
        try:
            args = ["git", "describe", "--tags"]
            result = subprocess.run(
                args,
                capture_output=True,
                text=True,
                shell=False,
            )  # nosec: B603
            if result.returncode != 0:
                return "0.0.0.0"  # nosec: B104
            return result.stdout.strip().split("-")[0] + ".0"
        except PermissionError or subprocess.CalledProcessError:
            return "0.0.0.0"  # nosec: B104

    @staticmethod
    def get_year() -> str:
        """
        Gets the year of the software.
        :return: The year of the software.
        """
        return str(datetime.datetime.now().year)


if __name__ == "__main__":
    model = VersionModel(PathConstants())
    print(model.version)
