from enum import Enum
from pathlib import Path
from typing import Optional, List
from pydantic import BaseModel, Field, field_validator


class URLType(str, Enum):
    BLOG = "blog"
    PDF = "pdf"
    CRAWL = "crawl"


class PromptsConfig(BaseModel):
    system_prompt: str = Field(default="You are a helpful assistant that creates newsletter content.")
    url_accessibility_prompt: str = Field(default="Can you access and read the content at this URL: ")
    llm_direct_summary_prompt: str = Field(default="Create a concise summary of the content at this URL for a newsletter: ")
    parsed_content_summary_prompt: str = Field(default="Create a concise summary of this content for a newsletter: ")
    pdf_summary_prompt: str = Field(default="Create a concise summary of this PDF content for a newsletter: ")
    image_generation_prompt: str = Field(default="Create a relevant image based on this content summary: ")


class AppConfig(BaseModel):
    prompts: PromptsConfig = Field(default_factory=PromptsConfig)
    model: str = Field(default="bedrock/anthropic.claude-sonnet-4-20250514-v1:0")
    max_tokens: int = Field(default=1024)
    temperature: float = Field(default=0.3)
    output_directory: str = Field(default="./output")
    output_filename: str = Field(default="newsletter.md")
    default_url_type: URLType = Field(default=URLType.BLOG)
    crawl_depth: int = Field(default=1)

    @field_validator('temperature')
    @classmethod
    def validate_temperature(cls, v):
        if not 0 <= v <= 2:
            raise ValueError('Temperature must be between 0 and 2')
        return v

    @field_validator('max_tokens')
    @classmethod
    def validate_max_tokens(cls, v):
        if v <= 0:
            raise ValueError('max_tokens must be positive')
        return v


class URLInput(BaseModel):
    url: str
    url_type: URLType = URLType.BLOG

    @classmethod
    def parse_url_string(cls, url_string: str, default_type: URLType = URLType.BLOG) -> "URLInput":
        """Parse URL string in format 'type:url' or just 'url'"""
        if ":" in url_string and url_string.split(":", 1)[0] in [t.value for t in URLType]:
            type_str, url = url_string.split(":", 1)
            url_type = URLType(type_str)
        else:
            url = url_string
            url_type = default_type

        return cls(url=url, url_type=url_type)


class ContentItem(BaseModel):
    url: str
    title: Optional[str] = None
    summary: Optional[str] = None
    image_path: Optional[str] = None
    error: Optional[str] = None


class ProcessingResult(BaseModel):
    items: List[ContentItem] = Field(default_factory=list)
    output_file: Optional[str] = None
    success_count: int = 0
    error_count: int = 0