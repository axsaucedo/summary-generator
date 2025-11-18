import time
import logging
from typing import Optional, List, Literal
from openai import OpenAI
from zign.api import get_token
from .models import AppConfig

logger = logging.getLogger(__name__)


class LLMClient:
    def __init__(self, config: AppConfig):
        self.config = config
        self._client = None
        self._setup_client()

    def _setup_client(self):
        """Initialize the OpenAI client with zLLM configuration"""
        try:
            ztoken = get_token('uid', ['uid'])
            self._client = OpenAI(
                api_key=ztoken,
                base_url="https://zllm.data.zalan.do/v1/"
            )
        except Exception as e:
            logger.error(f"Failed to initialize zLLM client: {e}")
            raise

    def _make_request(self, prompt: str, system_prompt: str = "", max_retries: int = 1, prompt_type: Literal['text', 'image'] = 'text') -> Optional[str]:
        """Make a request to the LLM with retry logic"""
        if prompt_type == 'text':
            tool_type = 'web_search_preview'
        elif prompt_type == 'image':
            tool_type = 'image_generation'
        else:
            logger.error(f"Wrong prompt type param provided: {prompt_type}")
            return None
        for attempt in range(max_retries):
            try:
                response = self._client.responses.create(
                    model=self.config.model,
                    input=prompt,
                    instructions=system_prompt,
                    temperature=self.config.temperature,
                    tools=[{ 'type': tool_type }],
                )

                if response.error:
                    logger.warning(f"Error response from LLM: {response.error}")
                    return None
                elif not response.output_text:
                    logger.warning("Empty response from LLM")
                    return None

                if prompt_type == 'image':
                    return response.output[0].result if response.output else None
                else:
                    return response.output_text

            except Exception as e:
                logger.warning(f"LLM request attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff
                else:
                    logger.error(f"All LLM request attempts failed: {e}")
                    return None

        return None

    def check_url_accessibility(self, url: str) -> bool:
        """Check if the LLM can access the URL content directly"""
        prompt = self.config.prompts.url_accessibility_prompt + url

        response = self._make_request(prompt, self.config.prompts.system_prompt)
        if response:
            # Look for yes/no in the response (case insensitive)
            response_lower = response.lower().strip()
            if "yes" in response_lower and "no" not in response_lower:
                return True
            elif "no" in response_lower:
                return False
            else:
                logger.warning(f"Ambiguous accessibility response: {response}")
                return False

        logger.warning("No response for URL accessibility check")
        return False

    def generate_summary_from_url(self, url: str) -> Optional[str]:
        """Generate summary when LLM can access URL directly"""
        prompt = self.config.prompts.llm_direct_summary_prompt + url

        return self._make_request(prompt, self.config.prompts.system_prompt)

    def generate_summary_from_content(self, content: str, content_type: str = "content") -> Optional[str]:
        """Generate summary from parsed content"""
        if content_type == "pdf":
            prompt = self.config.prompts.pdf_summary_prompt + content
        else:
            prompt = self.config.prompts.parsed_content_summary_prompt + content

        return self._make_request(prompt, self.config.prompts.system_prompt)

    def generate_image(self, summary: str) -> Optional[str]:
        """Generate image based on summary - placeholder for image generation"""
        return self._make_request(summary, self.config.prompts.system_prompt)

    def extract_title_from_content(self, content: str) -> Optional[str]:
        """Extract title from content using LLM"""
        prompt = f"Extract the main title from this content. Respond with only the title, no additional text: {content[:1000]}"

        return self._make_request(prompt, self.config.prompts.system_prompt, prompt_type='image')
