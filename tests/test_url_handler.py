import pytest
import responses
from src.url_handler import URLHandler
from src.models import URLType


class TestURLHandler:
    def setup_method(self):
        self.handler = URLHandler()

    @responses.activate
    def test_fetch_blog_content_success(self):
        html_content = """
        <html>
            <body>
                <article>
                    <h1>Test Article</h1>
                    <p>This is a test article with some content.</p>
                    <p>More content here for testing purposes.</p>
                </article>
            </body>
        </html>
        """
        responses.add(
            responses.GET,
            "https://example.com/article",
            body=html_content,
            status=200
        )

        content = self.handler.fetch_content("https://example.com/article", URLType.BLOG)
        assert content is not None
        assert "Test Article" in content
        assert "test article with some content" in content

    @responses.activate
    def test_fetch_blog_content_no_article_tag(self):
        html_content = """
        <html>
            <body>
                <div class="content">
                    <h1>Test Article</h1>
                    <p>Content in a div with class content. This needs to be longer to pass the content length threshold for testing purposes.</p>
                </div>
            </body>
        </html>
        """
        responses.add(
            responses.GET,
            "https://example.com/article",
            body=html_content,
            status=200
        )

        content = self.handler.fetch_content("https://example.com/article", URLType.BLOG)
        assert content is not None
        assert "Test Article" in content

    @responses.activate
    def test_extract_title_from_html(self):
        html_content = """
        <html>
            <head><title>Page Title</title></head>
            <body>
                <h1>Main Heading</h1>
                <p>Some content</p>
            </body>
        </html>
        """
        responses.add(
            responses.GET,
            "https://example.com/article",
            body=html_content,
            status=200
        )

        title = self.handler.extract_title_from_html("https://example.com/article")
        assert title == "Main Heading"  # h1 takes precedence over title tag

    @responses.activate
    def test_get_first_level_links(self):
        html_content = """
        <html>
            <body>
                <a href="/page1">Page 1</a>
                <a href="/page2">Page 2</a>
                <a href="https://external.com/page">External</a>
                <a href="#section">Section</a>
                <a href="mailto:test@example.com">Email</a>
            </body>
        </html>
        """
        responses.add(
            responses.GET,
            "https://example.com",
            body=html_content,
            status=200
        )

        links = self.handler._get_first_level_links("https://example.com")

        # Should include internal links but not external, mailto, or fragments
        assert "https://example.com/page1" in links
        assert "https://example.com/page2" in links
        assert not any("external.com" in link for link in links)
        assert not any("mailto:" in link for link in links)
        assert not any("#" in link for link in links)

    def test_is_pdf_url_by_extension(self):
        assert self.handler.is_pdf_url("https://example.com/document.pdf")
        assert not self.handler.is_pdf_url("https://example.com/page.html")

    @responses.activate
    def test_is_pdf_url_by_content_type(self):
        responses.add(
            responses.HEAD,
            "https://example.com/document",
            headers={"content-type": "application/pdf"},
            status=200
        )

        assert self.handler.is_pdf_url("https://example.com/document")

    @responses.activate
    def test_fetch_content_network_error(self):
        responses.add(
            responses.GET,
            "https://example.com/article",
            body=ConnectionError("Network error")
        )

        content = self.handler.fetch_content("https://example.com/article", URLType.BLOG)
        assert content is None