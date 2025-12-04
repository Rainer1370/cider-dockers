import argparse
import logging
import traceback
from pathlib import Path

from cider.core.logger import set_up_logger
from cider.core.post_updater import PostUpdater

logger = logging.getLogger(__name__)


def parse_post_updater():
    parser = argparse.ArgumentParser(
        description="Post-update script for Cider.",
    )
    parser.add_argument(
        "-r",
        "--root_path",
        type=str,
        help="Root path of the Cider installation.",
    )
    return parser.parse_args()


def main():
    set_up_logger("Post Updater")

    args = parse_post_updater()
    root_path = args.root_path
    try:
        if root_path:
            root_path = Path(root_path)

        config_migrator = PostUpdater(root_path=root_path)
        config_migrator.post_update_machines()
    except Exception as e:
        logger.error(f"Post updater failed due to an error: {e}")
        traceback.print_exc()
        exit(1)


if __name__ == "__main__":
    main()
