import logging
from typing import List, Optional
import base64
from .models import URLInput, ContentItem, URLType, AppConfig
from .llm_client import LLMClient
from .url_handler import URLHandler
from .pdf_processor import PDFProcessor

logger = logging.getLogger(__name__)


class ContentProcessor:
    def __init__(self, config: AppConfig):
        self.config = config
        self.llm_client = LLMClient(config)
        self.url_handler = URLHandler()
        self.pdf_processor = PDFProcessor()

    def process_urls(self, url_inputs: List[URLInput]) -> List[ContentItem]:
        """Process multiple URLs and return content items"""
        results = []

        for url_input in url_inputs:
            logger.info(f"Processing {url_input.url_type.value} URL: {url_input.url}")
            content_item = self.process_single_url(url_input)
            results.append(content_item)

        return results

    def process_single_url(self, url_input: URLInput) -> ContentItem:
        """Process a single URL using LLM-first approach"""
        content_item = ContentItem(url=url_input.url)

        try:
            if url_input.url_type == URLType.PDF:
                return self._process_pdf_url(content_item)
            else:
                return self._process_web_url(content_item, url_input.url_type)

        except Exception as e:
            logger.error(f"Error processing URL {url_input.url}: {e}")
            content_item.error = str(e)
            return content_item

    def _process_pdf_url(self, content_item: ContentItem) -> ContentItem:
        """Process PDF URL"""
        try:
            # For PDFs, skip LLM accessibility check and go straight to download/process
            pdf_result = self.pdf_processor.process_pdf_url(content_item.url)

            if pdf_result:
                title, content = pdf_result
                content_item.title = title

                # Generate summary from PDF content
                summary = self.llm_client.generate_summary_from_content(content, "pdf")
                if summary:
                    content_item.summary = summary
                else:
                    content_item.error = "Failed to generate summary from PDF content"
            else:
                content_item.error = "Failed to extract content from PDF"

        except Exception as e:
            logger.error(f"Error processing PDF {content_item.url}: {e}")
            content_item.error = str(e)

        return content_item

    def _process_web_url(self, content_item: ContentItem, url_type: URLType) -> ContentItem:
        """Process web URL (blog or crawl) using LLM-first approach"""
        try:
            # Stage 1: Check if LLM can access the URL directly
            logger.info(f"Checking LLM accessibility for {content_item.url}")
            can_access_directly = self.llm_client.check_url_accessibility(content_item.url)

            if can_access_directly:
                logger.info(f"LLM can access {content_item.url} directly")
                return self._process_with_direct_llm_access(content_item)
            else:
                logger.info(f"LLM cannot access {content_item.url}, using fallback approach")
                return self._process_with_fallback_parsing(content_item, url_type)

        except Exception as e:
            logger.error(f"Error processing web URL {content_item.url}: {e}")
            content_item.error = str(e)
            return content_item

    def _process_with_direct_llm_access(self, content_item: ContentItem) -> ContentItem:
        """Process URL when LLM can access it directly"""
        try:
            # Generate summary directly from URL
            summary = self.llm_client.generate_summary_from_url(content_item.url)
            if summary:
                content_item.summary = summary

                # Try to extract title from the HTML (for proper linking)
                title = self.url_handler.extract_title_from_html(content_item.url)
                if title:
                    content_item.title = title
                else:
                    # Fallback: ask LLM to extract title from the URL content
                    title = self.llm_client.extract_title_from_content(summary)
                    content_item.title = title or "Untitled"
            else:
                content_item.error = "Failed to generate summary via direct LLM access"

        except Exception as e:
            logger.error(f"Error with direct LLM access for {content_item.url}: {e}")
            content_item.error = str(e)

        return content_item

    def _process_with_fallback_parsing(self, content_item: ContentItem, url_type: URLType) -> ContentItem:
        """Process URL using BeautifulSoup fallback when LLM cannot access directly"""
        try:
            # Extract title first
            title = self.url_handler.extract_title_from_html(content_item.url)
            if title:
                content_item.title = title

            # Fetch content based on URL type
            content = self.url_handler.fetch_content(content_item.url, url_type)

            if content:
                # Generate summary from parsed content
                summary = self.llm_client.generate_summary_from_content(content)
                if summary:
                    content_item.summary = summary

                    # If we don't have a title yet, try to extract it from content
                    if not content_item.title:
                        title = self.llm_client.extract_title_from_content(content[:1000])
                        content_item.title = title or "Untitled"
                else:
                    content_item.error = "Failed to generate summary from parsed content"
            else:
                content_item.error = "Failed to extract content from URL"

        except Exception as e:
            logger.error(f"Error with fallback parsing for {content_item.url}: {e}")
            content_item.error = str(e)

        return content_item

    def generate_images(self, content_items: List[ContentItem], output_dir: str) -> List[ContentItem]:
        """Generate images for content items that have summaries"""
        print("here")
        for i, item in enumerate(content_items):
            if item.summary and not item.error:
                item.image_path = f"{output_dir}/images/article_{i+1}.png"
                logger.info(f"Generating image for {item.url}: {item.image_path}")
                image_base64 = self.llm_client.generate_image(item.summary)
                if not image_base64:
                    logger.error(f"Failed to generate image for {item.url}")
                else:
                    logger.info(f"content of image file: {image_base64}")
                    logger.info(f"content of image file decode: {base64.b64decode(image_base64)}")
                    with open(item.image_path, 'wb') as f:
                        f.write(base64.b64decode(image_base64))

        return content_items

    def parse_urls_from_file(self, file_path: str) -> List[URLInput]:
        """Parse URLs from input file"""
        try:
            url_inputs = []
            with open(file_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if line and not line.startswith('#'):  # Skip empty lines and comments
                        try:
                            url_input = URLInput.parse_url_string(line, self.config.default_url_type)
                            url_inputs.append(url_input)
                        except Exception as e:
                            logger.warning(f"Invalid URL format on line {line_num}: {line} - {e}")

            logger.info(f"Parsed {len(url_inputs)} URLs from {file_path}")
            return url_inputs

        except Exception as e:
            logger.error(f"Error reading URLs from file {file_path}: {e}")
            return []
