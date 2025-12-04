from collections import defaultdict
from pathlib import Path


def find_text(
    search_text: str,
    content: list[str] | str | Path,
    match_all_occurrences: bool = False,
    reverse_indexes: bool = False,
) -> list[int]:
    """
    Checks if the given search text is in the content and will return the line number
    if found.
    :param search_text: The text to search for.
    :param content: The content to look for the search text in.
        Can be a list of strings, a string or a Path object. A string indicates the
        content of a file as one string not the file path.
    :param match_all_occurrences: If True, will return all occurrences of the search
        text with their line numbers.
    :param reverse_indexes: If True, the returned indexes will be in descending order.
    :return: The line number where the search text is found, or None if not found.
    """
    if isinstance(content, Path):
        content = content.read_text()
    elif isinstance(content, str):
        content = content.splitlines()

    matches = []
    for line_number, line in enumerate(content):
        if search_text in line:
            matches.append(line_number)

            if not match_all_occurrences:
                # If we only want the first occurrence, break out of the loop
                break

    if reverse_indexes:
        matches.reverse()

    return matches


def recursive_default_dict() -> defaultdict:
    """
    Creates a recursive default dict that can be used to create nested dictionaries of
    any length.
    This is done by returning a default dict that calls itself as the default factory.

    :return: A default dict that can create nested dictionaries.
    """
    return defaultdict(recursive_default_dict)  # type: ignore
