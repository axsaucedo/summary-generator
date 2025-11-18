# Updated CLI Newsletter Content Generator Implementation Plan

## Project Structure
```
llm-summary-generator/
├── src/
│   ├── __init__.py
│   ├── cli.py              # Main Typer CLI interface
│   ├── config.py           # YAML config handling
│   ├── llm_client.py       # zLLM client wrapper
│   ├── content_processor.py # URL processing with LLM-first approach
│   ├── url_handler.py      # Handle different URL types (blog, PDF, crawl)
│   ├── pdf_processor.py    # PDF download and processing
│   ├── crawler.py          # First-level link crawling
│   ├── output_formatter.py # Markdown output generation
│   └── models.py           # Pydantic models for config and data
├── tests/
│   ├── __init__.py
│   ├── test_cli.py
│   ├── test_content_processor.py
│   ├── test_url_handler.py
│   ├── test_llm_client.py
│   ├── test_output_formatter.py
│   └── fixtures/           # Mock data and responses
├── config.yaml             # Default configuration file
├── main.py                 # Entry point (update existing)
└── pyproject.toml          # Update dependencies
```

## Implementation Steps

### 1. Update Dependencies
- Add `typer`, `pyyaml`, `pydantic`, `requests`, `beautifulsoup4`, `pymupdf`
- Add `pytest`, `pytest-mock`, `responses` for testing

### 2. Simplified Configuration System
- Clean prompts without string parameters
- Logic handles appending URLs/content directly in code

### 3. LLM-First Content Processing Pipeline
**Stage 1: Accessibility Test**
- Append URL to accessibility prompt
- Parse yes/no response to determine processing method

**Stage 2A: Direct LLM Processing** (if accessible)
- Append URL to direct processing prompt

**Stage 2B: Fallback Processing** (if not accessible)
- Fetch content using requests/BeautifulSoup
- Append parsed content to fallback prompt

### 4. URL Type Handling
- **blog** (default): Standard web page processing
- **pdf**: Download PDF, extract text with PyMuPDF, process content
- **crawl**: Extract first-level links, process each sub-page

### 5. Output Format & Structure
**Directory Structure:**
```
output-directory/
├── newsletter.md           # Main output file
└── images/                 # Generated images folder
    ├── article_1.png
    ├── article_2.png
    └── ...
```

**Markdown Format:**
```markdown
# Newsletter Content

## [Article Title](https://example.com/article1)

Summary of the article content goes here...

![Article Image](./images/article_1.png)

## [Another Article Title](https://example.com/article2)

Summary of the second article content goes here...

![Article Image](./images/article_2.png)
```

### 6. Testing Strategy
- Mock LLM API responses for different scenarios
- Mock HTTP requests for URL fetching
- Unit tests for each component
- Integration tests for complete workflows
- Test markdown generation and image storage
- Fixtures for sample HTML, PDF, and API responses

### 7. CLI Interface
```bash
# Process single URL with type specification
python -m src.cli process \"blog:https://example.com/article\"

# Process PDF URL
python -m src.cli process \"pdf:https://example.com/doc.pdf\"

# Process with crawling
python -m src.cli process \"crawl:https://example.com\"

# Process URL without type (defaults to blog)
python -m src.cli process \"https://example.com/article\"

# Process multiple URLs directly
python -m src.cli process \"blog:https://example.com/article1\" \"pdf:https://example.com/doc.pdf\" \"https://example.com/article2\"

# Process multiple URLs from file
python -m src.cli process-file urls.txt

# Use custom config
python -m src.cli process \"blog:https://example.com\" --config custom.yaml

# Specify output directory
python -m src.cli process \"blog:https://example.com\" --output-dir ./newsletter-content
```

### 8. Simplified Configuration File
```yaml
prompts:
  system_prompt: \"You are a helpful assistant that creates newsletter content.\"
  url_accessibility_prompt: \"Can you access and read the content at this URL: \"
  llm_direct_summary_prompt: \"Create a concise summary of the content at this URL for a newsletter: \"
  parsed_content_summary_prompt: \"Create a concise summary of this content for a newsletter: \"
  pdf_summary_prompt: \"Create a concise summary of this PDF content for a newsletter: \"
  image_generation_prompt: \"Create a relevant image based on this content summary: \"

model: \"bedrock/anthropic.claude-sonnet-4-20250514-v1:0\"
max_tokens: 1024
temperature: 0.3
output_directory: \"./output\"
output_filename: \"newsletter.md\"
default_url_type: \"blog\"
crawl_depth: 1  # First-level links only
```

### 9. URLs Input File Format
```
blog:https://example.com/article1
pdf:https://example.com/doc.pdf
crawl:https://example.com/site
https://example.com/article2  # defaults to blog (no type prefix)
```

## Key Features
- **Smart Processing**: LLM accessibility test before fallback
- **Multi-type Support**: Blog, PDF, and crawling capabilities
- **PyMuPDF Integration**: Robust PDF text extraction
- **Structured Markdown Output**: Title with link, summary, and image per article
- **Organized Image Storage**: Images saved in dedicated /images subfolder
- **Comprehensive Testing**: Full test coverage with mocking
- **Simplified Prompts**: Clean prompts with programmatic content appending
- **Flexible URL Format**: Optional type prefix with sensible defaults for both CLI and file input
- **Multiple URL Support**: Process multiple URLs in single CLI command
- **Robust Error Handling**: Graceful fallbacks and retry logic

