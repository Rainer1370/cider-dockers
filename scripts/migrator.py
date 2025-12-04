import argparse
import logging
import traceback
from pathlib import Path

from cider.core.logger import set_up_logger
from cider.core.migrator import CiderMigrator

logger = logging.getLogger(__name__)


def parse_migrator_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=CiderMigrator.__doc__)
    parser.add_argument(
        "-r", "--root_path", help="The root path in which to run the migration on."
    )
    parser.add_argument("-v", "--version", help="The version number to migrate to.")
    parser.add_argument(
        "-s",
        "--skip_base_files",
        action="store_true",
        help="Skip common files when migrating.",
    )
    parser.add_argument(
        "-o", "--output_path", help="The output path for the migration changes."
    )

    return parser.parse_args()


def main():
    try:
        set_up_logger("Migrator")

        arguments = parse_migrator_args()

        root_path = arguments.root_path
        output_path = arguments.output_path

        if root_path is not None:
            root_path = Path(arguments.root_path)

        if output_path is not None:
            output_path = Path(output_path)

        migrator = CiderMigrator(
            root_path=root_path,
            output_folder=output_path,
            stop_version=arguments.version,
            skip_base_files=arguments.skip_base_files,
        )

        migrator.update_machines()

    except Exception as e:
        logger.error(e)
        traceback.print_exc()
        exit(1)


if __name__ == "__main__":
    main()
