import logging
from datetime import datetime
from pathlib import Path
from typing import List
from .models import ContentItem, ProcessingResult, AppConfig

logger = logging.getLogger(__name__)


class OutputFormatter:
    def __init__(self, config: AppConfig):
        self.config = config

    def generate_markdown_output(self, content_items: List[ContentItem], output_dir: str) -> ProcessingResult:
        """Generate markdown newsletter file with all content items"""
        try:
            # Create output directory if it doesn't exist
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)

            # Create images directory
            images_path = output_path / "images"
            images_path.mkdir(exist_ok=True)

            # Generate markdown content
            markdown_content = self._generate_markdown_content(content_items)

            # Write to output file
            output_file = output_path / self.config.output_filename
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(markdown_content)

            # Count successful and failed items
            success_count = len([item for item in content_items if item.summary and not item.error])
            error_count = len([item for item in content_items if item.error])

            logger.info(f"Generated newsletter at {output_file}")
            logger.info(f"Processed {len(content_items)} items: {success_count} successful, {error_count} failed")

            return ProcessingResult(
                items=content_items,
                output_file=str(output_file),
                success_count=success_count,
                error_count=error_count
            )

        except Exception as e:
            logger.error(f"Error generating markdown output: {e}")
            return ProcessingResult(
                items=content_items,
                success_count=0,
                error_count=len(content_items)
            )

    def _generate_markdown_content(self, content_items: List[ContentItem]) -> str:
        """Generate the actual markdown content"""
        lines = []

        # Header
        lines.append("# Newsletter Content")
        lines.append("")
        lines.append(f"*Generated on {datetime.now().strftime('%B %d, %Y at %I:%M %p')}*")
        lines.append("")

        # Process each content item
        for i, item in enumerate(content_items, 1):
            if item.error:
                lines.extend(self._format_error_item(item, i))
            else:
                lines.extend(self._format_success_item(item, i))

        # Footer with summary
        lines.append("")
        lines.append("---")
        lines.append("")
        success_count = len([item for item in content_items if item.summary and not item.error])
        error_count = len([item for item in content_items if item.error])
        lines.append(f"**Summary:** {len(content_items)} items processed - {success_count} successful, {error_count} failed")

        return "\n".join(lines)

    def _format_success_item(self, item: ContentItem, index: int) -> List[str]:
        """Format a successful content item as markdown"""
        lines = []

        # Title with link
        if item.title:
            lines.append(f"## [{item.title}]({item.url})")
        else:
            lines.append(f"## [Article {index}]({item.url})")

        lines.append("")

        # Summary
        if item.summary:
            lines.append(item.summary)
        else:
            lines.append("*No summary available*")

        lines.append("")

        # Image (placeholder for now)
        if item.image_path:
            lines.append(f"![Article Image]({item.image_path})")
        else:
            lines.append(f"![Article Image](./images/article_{index}.png)")

        lines.append("")
        return lines

    def _format_error_item(self, item: ContentItem, index: int) -> List[str]:
        """Format a failed content item as markdown"""
        lines = [
            f"## [Failed to Process]({item.url})",
            "",
            f"**Error:** {item.error}",
            "",
        ]
        return lines

    def generate_summary_report(self, result: ProcessingResult) -> str:
        """Generate a summary report of the processing results"""
        lines = [
            "# Processing Summary Report",
            "",
            f"**Total Items:** {len(result.items)}",
            f"**Successful:** {result.success_count}",
            f"**Failed:** {result.error_count}",
            "",
        ]

        if result.error_count > 0:
            lines.extend([
                "## Failed Items:",
                ""
            ])

            for item in result.items:
                if item.error:
                    lines.extend([
                        f"- **{item.url}**",
                        f"  Error: {item.error}",
                        ""
                    ])

        if result.output_file:
            lines.extend([
                f"**Output File:** {result.output_file}",
                ""
            ])

        return "\n".join(lines)

    def save_urls_template(self, output_path: str) -> None:
        """Save a template URLs file for user reference"""
        template_content = """# Newsletter URLs Template
# Format: [type:]url where type can be blog, pdf, or crawl
# If no type is specified, 'blog' is assumed

# Blog posts (default type)
https://example.com/article1
blog:https://example.com/article2

# PDF documents
pdf:https://example.com/document.pdf

# Crawl sites (will process main page + first-level links)
crawl:https://example.com/site

# Comments start with # and are ignored
"""

        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(template_content)
            logger.info(f"Saved URLs template to {output_path}")
        except Exception as e:
            logger.error(f"Error saving URLs template: {e}")

    def validate_output_directory(self, output_dir: str) -> bool:
        """Validate and prepare output directory"""
        try:
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)

            # Test write permissions
            test_file = output_path / ".test_write"
            test_file.write_text("test")
            test_file.unlink()

            return True

        except Exception as e:
            logger.error(f"Cannot use output directory {output_dir}: {e}")
            return False