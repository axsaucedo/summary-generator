import time
import logging
from typing import Optional, List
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

    def _make_request(self, messages: List[dict], max_retries: int = 3) -> Optional[str]:
        """Make a request to the LLM with retry logic"""
        for attempt in range(max_retries):
            try:
                completion = self._client.chat.completions.create(
                    model=self.config.model,
                    messages=messages,
                    max_tokens=self.config.max_tokens,
                    temperature=self.config.temperature,
                    n=1,
                    stream=False
                )

                if completion.choices and completion.choices[0].message:
                    return completion.choices[0].message.content.strip()
                else:
                    logger.warning("Empty response from LLM")
                    return None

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
        messages = [
            {"role": "system", "content": self.config.prompts.system_prompt},
            {"role": "user", "content": prompt}
        ]

        response = self._make_request(messages)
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
        messages = [
            {"role": "system", "content": self.config.prompts.system_prompt},
            {"role": "user", "content": prompt}
        ]

        return self._make_request(messages)

    def generate_summary_from_content(self, content: str, content_type: str = "content") -> Optional[str]:
        """Generate summary from parsed content"""
        if content_type == "pdf":
            prompt = self.config.prompts.pdf_summary_prompt + content
        else:
            prompt = self.config.prompts.parsed_content_summary_prompt + content

        messages = [
            {"role": "system", "content": self.config.prompts.system_prompt},
            {"role": "user", "content": prompt}
        ]

        return self._make_request(messages)

    def generate_image(self, summary: str) -> Optional[str]:
        """Generate image based on summary - placeholder for image generation"""
        # Note: This is a placeholder as the current zLLM setup may not support image generation
        # In a real implementation, this would call an image generation API
        logger.info("Image generation requested but not implemented yet")
        return None

    def extract_title_from_content(self, content: str) -> Optional[str]:
        """Extract title from content using LLM"""
        prompt = f"Extract the main title from this content. Respond with only the title, no additional text: {content[:1000]}"
        messages = [
            {"role": "system", "content": "You are a helpful assistant that extracts titles from content."},
            {"role": "user", "content": prompt}
        ]

        return self._make_request(messages)