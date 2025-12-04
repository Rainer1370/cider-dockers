from cider.core.defect_correction import parse_arguments_for_defect_files
from cider.core.logger import set_up_logger


def main():
    """
    Type 'python -m generate_defect_files.py -h' for more information.

    Type 'python generate_defect_files.py <source_type> -h' for more information
    on each source type.
    """
    set_up_logger(__name__)
    parse_arguments_for_defect_files()


if __name__ == "__main__":
    main()
