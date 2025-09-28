import pytest
import tempfile
from pathlib import Path
from src.output_formatter import OutputFormatter
from src.models import AppConfig, ContentItem


class TestOutputFormatter:
    def setup_method(self):
        self.config = AppConfig()
        self.formatter = OutputFormatter(self.config)

    def test_generate_markdown_content_success(self):
        content_items = [
            ContentItem(
                url="https://example.com/article1",
                title="Test Article 1",
                summary="This is a summary of the first article.",
                image_path="./images/article_1.png"
            ),
            ContentItem(
                url="https://example.com/article2",
                title="Test Article 2",
                summary="This is a summary of the second article.",
                image_path="./images/article_2.png"
            )
        ]

        markdown = self.formatter._generate_markdown_content(content_items)

        assert "# Newsletter Content" in markdown
        assert "[Test Article 1](https://example.com/article1)" in markdown
        assert "[Test Article 2](https://example.com/article2)" in markdown
        assert "This is a summary of the first article." in markdown
        assert "![Article Image](./images/article_1.png)" in markdown
        assert "2 items processed - 2 successful, 0 failed" in markdown

    def test_generate_markdown_content_with_errors(self):
        content_items = [
            ContentItem(
                url="https://example.com/article1",
                title="Test Article 1",
                summary="This is a summary.",
            ),
            ContentItem(
                url="https://example.com/failed",
                error="Failed to fetch content"
            )
        ]

        markdown = self.formatter._generate_markdown_content(content_items)

        assert "[Test Article 1](https://example.com/article1)" in markdown
        assert "[Failed to Process](https://example.com/failed)" in markdown
        assert "**Error:** Failed to fetch content" in markdown
        assert "2 items processed - 1 successful, 1 failed" in markdown

    def test_generate_markdown_output_creates_directory(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / "newsletter_output"
            content_items = [
                ContentItem(
                    url="https://example.com/article",
                    title="Test Article",
                    summary="Test summary"
                )
            ]

            result = self.formatter.generate_markdown_output(content_items, str(output_dir))

            assert output_dir.exists()
            assert (output_dir / "images").exists()
            assert (output_dir / "newsletter.md").exists()
            assert result.success_count == 1
            assert result.error_count == 0

    def test_generate_summary_report(self):
        from src.models import ProcessingResult

        content_items = [
            ContentItem(url="https://example.com/success", summary="Success"),
            ContentItem(url="https://example.com/failed", error="Failed")
        ]

        result = ProcessingResult(
            items=content_items,
            success_count=1,
            error_count=1,
            output_file="/path/to/newsletter.md"
        )

        report = self.formatter.generate_summary_report(result)

        assert "**Total Items:** 2" in report
        assert "**Successful:** 1" in report
        assert "**Failed:** 1" in report
        assert "https://example.com/failed" in report
        assert "Error: Failed" in report

    def test_save_urls_template(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
            temp_path = f.name

        try:
            self.formatter.save_urls_template(temp_path)
            assert Path(temp_path).exists()

            with open(temp_path, 'r') as f:
                content = f.read()

            assert "# Newsletter URLs Template" in content
            assert "blog:https://example.com" in content
            assert "pdf:https://example.com" in content
            assert "crawl:https://example.com" in content
        finally:
            Path(temp_path).unlink()

    def test_validate_output_directory_success(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            assert self.formatter.validate_output_directory(temp_dir)

    def test_validate_output_directory_creates_missing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            new_dir = Path(temp_dir) / "new_output_dir"
            assert self.formatter.validate_output_directory(str(new_dir))
            assert new_dir.exists()