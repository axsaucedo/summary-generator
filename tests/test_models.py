import pytest
from src.models import URLInput, URLType, AppConfig, PromptsConfig


class TestURLInput:
    def test_parse_url_string_with_type(self):
        url_input = URLInput.parse_url_string("blog:https://example.com")
        assert url_input.url == "https://example.com"
        assert url_input.url_type == URLType.BLOG

    def test_parse_url_string_without_type(self):
        url_input = URLInput.parse_url_string("https://example.com")
        assert url_input.url == "https://example.com"
        assert url_input.url_type == URLType.BLOG

    def test_parse_url_string_pdf_type(self):
        url_input = URLInput.parse_url_string("pdf:https://example.com/doc.pdf")
        assert url_input.url == "https://example.com/doc.pdf"
        assert url_input.url_type == URLType.PDF

    def test_parse_url_string_crawl_type(self):
        url_input = URLInput.parse_url_string("crawl:https://example.com")
        assert url_input.url == "https://example.com"
        assert url_input.url_type == URLType.CRAWL

    def test_parse_url_string_invalid_type(self):
        # Should default to blog for invalid type
        url_input = URLInput.parse_url_string("invalid:https://example.com")
        assert url_input.url == "invalid:https://example.com"
        assert url_input.url_type == URLType.BLOG

    def test_parse_url_string_with_custom_default(self):
        url_input = URLInput.parse_url_string("https://example.com", URLType.PDF)
        assert url_input.url == "https://example.com"
        assert url_input.url_type == URLType.PDF


class TestAppConfig:
    def test_default_config(self):
        config = AppConfig()
        assert config.model == "bedrock/anthropic.claude-sonnet-4-20250514-v1:0"
        assert config.max_tokens == 1024
        assert config.temperature == 0.3
        assert config.default_url_type == URLType.BLOG

    def test_temperature_validation(self):
        with pytest.raises(ValueError):
            AppConfig(temperature=3.0)

        with pytest.raises(ValueError):
            AppConfig(temperature=-1.0)

    def test_max_tokens_validation(self):
        with pytest.raises(ValueError):
            AppConfig(max_tokens=0)

        with pytest.raises(ValueError):
            AppConfig(max_tokens=-100)

    def test_prompts_config(self):
        config = AppConfig()
        assert isinstance(config.prompts, PromptsConfig)
        assert "helpful assistant" in config.prompts.system_prompt