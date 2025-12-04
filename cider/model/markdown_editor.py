from pathlib import Path

import markdown
from PySide6.QtCore import QModelIndex

from cider.core.constants import PathConstants


class MarkDownEditorModel:
    def __init__(self, constants: PathConstants):
        self.constants = constants
        self.files = self.get_files()
        self.markdown_style = self.get_markdown_style()

    def get_markdown_style(self) -> str:
        """
        Reads in the markdown style prefix that is to be appended to all markdown files
        before showing to the user to get the style right
        :return: The markdown style in text format
        """
        return self.constants.MARKDOWN_STYLE_FILE.read_text()

    def get_files(self) -> list[Path]:
        """
        Gets the markdown files in the documents and root folder
        """
        cider_path = self.constants._cider_root
        cider_markdown = list(cider_path.glob("*.md"))
        docs_markdown = list((cider_path / "docs").rglob("*.md"))
        return cider_markdown + docs_markdown

    def convert_markdown_file_to_html(
        self, index: QModelIndex, data_role: int
    ) -> tuple[str, Path]:
        file: Path = index.data(data_role)
        html_content = self.get_html_content(file)
        return self.markdown_style + html_content, file

    @staticmethod
    def get_html_content(file_path: Path) -> str:
        """
        Turns the markdown file's text into html style content.
        :param file_path: The path to the file to turn into html content.
        :return: The html content.
        """
        md_content = file_path.read_text(encoding="utf-8")

        html_content = markdown.markdown(
            md_content, extensions=["extra", "codehilite", "toc"]
        )
        return html_content

    def get_initial_content(self) -> tuple[str, Path]:
        """
        Gets a blank website for the initial view of the markdown viewer.
        :return: A tuple of the blank website content, and the mock path
        """
        return self.get_markdown_style(), Path("")
