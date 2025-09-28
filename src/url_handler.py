import logging
import requests
from typing import Optional, List
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from .models import URLType, URLInput

logger = logging.getLogger(__name__)


class URLHandler:
    def __init__(self, timeout: int = 30):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })

    def fetch_content(self, url: str, url_type: URLType) -> Optional[str]:
        """Fetch and parse content based on URL type"""
        try:
            if url_type == URLType.BLOG:
                return self._fetch_blog_content(url)
            elif url_type == URLType.PDF:
                # PDF handling will be delegated to PDF processor
                return None
            elif url_type == URLType.CRAWL:
                return self._fetch_crawled_content(url)
            else:
                logger.error(f"Unsupported URL type: {url_type}")
                return None

        except Exception as e:
            logger.error(f"Error fetching content from {url}: {e}")
            return None

    def _fetch_blog_content(self, url: str) -> Optional[str]:
        """Fetch and parse blog/article content"""
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Remove script and style elements
            for script in soup(["script", "style", "nav", "footer", "header", "aside"]):
                script.decompose()

            # Try to find main content areas
            content_selectors = [
                'article',
                'main',
                '.content',
                '.post-content',
                '.entry-content',
                '#content',
                '.article-body',
                '.post-body'
            ]

            content = None
            for selector in content_selectors:
                element = soup.select_one(selector)
                if element:
                    content = element.get_text(strip=True, separator=' ')
                    break

            # Fallback to body if no specific content found
            if not content:
                body = soup.find('body')
                if body:
                    content = body.get_text(strip=True, separator=' ')

            if content and len(content) > 50:  # Ensure we have substantial content
                return content
            else:
                logger.warning(f"Insufficient content extracted from {url}")
                return None

        except Exception as e:
            logger.error(f"Error parsing blog content from {url}: {e}")
            return None

    def _fetch_crawled_content(self, url: str) -> Optional[str]:
        """Fetch content from the main page and first-level links"""
        try:
            # First, get content from the main page
            main_content = self._fetch_blog_content(url)
            if not main_content:
                logger.warning(f"Could not fetch main content from {url}")
                return None

            # Get first-level links
            links = self._get_first_level_links(url)
            all_content = [main_content]

            # Fetch content from first-level links (limit to prevent too much content)
            for link in links[:5]:  # Limit to 5 links to prevent overwhelming content
                link_content = self._fetch_blog_content(link)
                if link_content:
                    all_content.append(f"\n\n--- Content from {link} ---\n{link_content}")

            return "\n".join(all_content)

        except Exception as e:
            logger.error(f"Error crawling content from {url}: {e}")
            return None

    def _get_first_level_links(self, url: str) -> List[str]:
        """Extract first-level links from a webpage"""
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')
            base_domain = urlparse(url).netloc

            links = []
            for link in soup.find_all('a', href=True):
                href = link['href']

                # Convert relative URLs to absolute
                absolute_url = urljoin(url, href)
                parsed_url = urlparse(absolute_url)

                # Only include links from the same domain and avoid common non-content pages
                if (parsed_url.netloc == base_domain and
                    not any(exclude in absolute_url.lower() for exclude in
                           ['#', 'javascript:', 'mailto:', 'tel:', '.pdf', '.jpg', '.png', '.gif',
                            'contact', 'about', 'privacy', 'terms', 'login', 'register'])):
                    links.append(absolute_url)

            # Remove duplicates and limit
            unique_links = list(dict.fromkeys(links))
            logger.info(f"Found {len(unique_links)} first-level links from {url}")
            return unique_links

        except Exception as e:
            logger.error(f"Error extracting links from {url}: {e}")
            return []

    def extract_title_from_html(self, url: str) -> Optional[str]:
        """Extract title from HTML page"""
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Try various title sources
            title_selectors = [
                'h1',
                'title',
                '.entry-title',
                '.post-title',
                '.article-title',
                '[property="og:title"]',
                '[name="twitter:title"]'
            ]

            for selector in title_selectors:
                element = soup.select_one(selector)
                if element:
                    if selector in ['[property="og:title"]', '[name="twitter:title"]']:
                        title = element.get('content', '').strip()
                    else:
                        title = element.get_text(strip=True)

                    if title and len(title) > 5:  # Ensure meaningful title
                        return title

            logger.warning(f"Could not extract title from {url}")
            return None

        except Exception as e:
            logger.error(f"Error extracting title from {url}: {e}")
            return None

    def is_pdf_url(self, url: str) -> bool:
        """Check if URL points to a PDF file"""
        try:
            # Check URL extension first
            if url.lower().endswith('.pdf'):
                return True

            # Make a HEAD request to check content type
            response = self.session.head(url, timeout=self.timeout, allow_redirects=True)
            content_type = response.headers.get('content-type', '').lower()
            return 'application/pdf' in content_type

        except Exception as e:
            logger.warning(f"Could not determine if {url} is PDF: {e}")
            return False