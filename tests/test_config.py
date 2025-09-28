import pytest
import tempfile
import yaml
from pathlib import Path
from src.config import load_config, save_default_config
from src.models import AppConfig, URLType


class TestConfig:
    def test_load_config_nonexistent_file(self):
        config = load_config("nonexistent.yaml")
        assert isinstance(config, AppConfig)
        assert config.model == "bedrock/anthropic.claude-sonnet-4-20250514-v1:0"

    def test_load_config_with_custom_values(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump({
                'model': 'custom-model',
                'max_tokens': 2048,
                'temperature': 0.7,
                'default_url_type': 'pdf'
            }, f)
            temp_path = f.name

        try:
            config = load_config(temp_path)
            assert config.model == 'custom-model'
            assert config.max_tokens == 2048
            assert config.temperature == 0.7
            assert config.default_url_type == URLType.PDF
        finally:
            Path(temp_path).unlink()

    def test_save_default_config(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            temp_path = f.name

        try:
            save_default_config(temp_path)
            assert Path(temp_path).exists()

            # Load and verify the saved config
            with open(temp_path, 'r') as f:
                config_data = yaml.safe_load(f)

            assert 'model' in config_data
            assert 'prompts' in config_data
            assert config_data['max_tokens'] == 1024
        finally:
            Path(temp_path).unlink()

    def test_load_config_with_partial_data(self):
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            yaml.dump({
                'model': 'custom-model',
                'prompts': {
                    'system_prompt': 'Custom system prompt'
                }
            }, f)
            temp_path = f.name

        try:
            config = load_config(temp_path)
            assert config.model == 'custom-model'
            assert config.prompts.system_prompt == 'Custom system prompt'
            # Other values should be defaults
            assert config.max_tokens == 1024
            assert config.temperature == 0.3
        finally:
            Path(temp_path).unlink()