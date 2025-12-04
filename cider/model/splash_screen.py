from cider.core.constants import PathConstants


class SplashScreenModel:
    def __init__(self, constants: PathConstants):
        self.constants = constants
        self.splash_screen_image = (
            self.constants.ICONS_FOLDER / "splashscreen_Cider.png"
        )
