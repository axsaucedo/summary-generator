import logging
import tempfile
import requests
from pathlib import Path
from typing import Optional, Tuple
import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


class PDFProcessor:
    def __init__(self, timeout: int = 60):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

    def process_pdf_url(self, url: str) -> Optional[Tuple[str, str]]:
        """Download and process PDF from URL, return (title, content)"""
        try:
            # Download PDF to temporary file
            with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
                temp_path = temp_file.name

            if self._download_pdf(url, temp_path):
                return self._extract_text_from_pdf(temp_path)
            else:
                logger.error(f"Failed to download PDF from {url}")
                return None

        except Exception as e:
            logger.error(f"Error processing PDF from {url}: {e}")
            return None
        finally:
            # Clean up temporary file
            try:
                Path(temp_path).unlink(missing_ok=True)
            except:
                pass

    def _download_pdf(self, url: str, output_path: str) -> bool:
        """Download PDF file from URL"""
        try:
            response = self.session.get(url, timeout=self.timeout, stream=True)
            response.raise_for_status()

            # Verify it's actually a PDF
            content_type = response.headers.get('content-type', '').lower()
            if 'application/pdf' not in content_type and not url.lower().endswith('.pdf'):
                logger.warning(f"URL {url} may not be a PDF (content-type: {content_type})")

            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)

            logger.info(f"Downloaded PDF from {url} to {output_path}")
            return True

        except Exception as e:
            logger.error(f"Error downloading PDF from {url}: {e}")
            return False

    def _extract_text_from_pdf(self, pdf_path: str) -> Optional[Tuple[str, str]]:
        """Extract text and title from PDF file using PyMuPDF"""
        try:
            doc = fitz.open(pdf_path)

            if len(doc) == 0:
                logger.warning(f"PDF {pdf_path} has no pages")
                return None

            # Extract title from document metadata or first page
            title = self._extract_title(doc)

            # Extract text from all pages
            full_text = ""
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                page_text = page.get_text()

                if page_text.strip():
                    full_text += f"\n\n--- Page {page_num + 1} ---\n{page_text.strip()}"

            doc.close()

            if full_text.strip():
                logger.info(f"Extracted {len(full_text)} characters from PDF")
                return title, full_text.strip()
            else:
                logger.warning(f"No text content found in PDF {pdf_path}")
                return None

        except Exception as e:
            logger.error(f"Error extracting text from PDF {pdf_path}: {e}")
            return None

    def _extract_title(self, doc) -> Optional[str]:
        """Extract title from PDF metadata or first page content"""
        try:
            # First try metadata
            metadata = doc.metadata
            if metadata and metadata.get('title'):
                title = metadata['title'].strip()
                if title and len(title) > 2:
                    return title

            # Try to extract from first page
            if len(doc) > 0:
                first_page = doc.load_page(0)
                first_page_text = first_page.get_text()

                if first_page_text:
                    # Take first line that looks like a title (not too short, not too long)
                    lines = [line.strip() for line in first_page_text.split('\n') if line.strip()]
                    for line in lines[:5]:  # Check first 5 lines
                        if 10 <= len(line) <= 200 and not line.isdigit():
                            return line

            logger.warning("Could not extract title from PDF")
            return "Untitled Document"

        except Exception as e:
            logger.error(f"Error extracting title from PDF: {e}")
            return "Untitled Document"

    def process_local_pdf(self, file_path: str) -> Optional[Tuple[str, str]]:
        """Process a local PDF file"""
        try:
            if not Path(file_path).exists():
                logger.error(f"PDF file not found: {file_path}")
                return None

            return self._extract_text_from_pdf(file_path)

        except Exception as e:
            logger.error(f"Error processing local PDF {file_path}: {e}")
            return None