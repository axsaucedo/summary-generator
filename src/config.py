import yaml
from pathlib import Path
from typing import Optional
from .models import AppConfig


def load_config(config_path: Optional[str] = None) -> AppConfig:
    """Load configuration from YAML file or use defaults"""
    if config_path is None:
        config_path = "config.yaml"

    config_file = Path(config_path)

    if config_file.exists():
        with open(config_file, 'r', encoding='utf-8') as f:
            config_data = yaml.safe_load(f) or {}
        return AppConfig(**config_data)
    else:
        return AppConfig()


def save_default_config(config_path: str = "config.yaml") -> None:
    """Save default configuration to YAML file"""
    default_config = AppConfig()
    config_data = default_config.model_dump()

    # Convert enum to string for YAML serialization
    if 'default_url_type' in config_data:
        config_data['default_url_type'] = config_data['default_url_type'].value if hasattr(config_data['default_url_type'], 'value') else str(config_data['default_url_type'])

    with open(config_path, 'w', encoding='utf-8') as f:
        yaml.dump(config_data, f, default_flow_style=False, indent=2)