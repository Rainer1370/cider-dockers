from cider.core.udev_rules import UdevRules


def main() -> None:
    """
    Type 'python -m generate_udev_rules.py -h' for more information.

    Type 'python generate_udev_rules.py <source_type> -h' for more information on
    each source type.
    """
    arguments = UdevRules.get_arguments()
    UdevRules(
        arguments.RULES_FILENAME,
        arguments.USB_PORT,
        arguments.bus,
        arguments.test,
        arguments.alias,
    ).generate_rules()


if __name__ == "__main__":
    main()
