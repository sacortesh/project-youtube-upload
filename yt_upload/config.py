from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass
class Config:
    client_secrets_path: str = "client_secret.json"
    token_path: str = "token.json"
    default_privacy: str = "private"
    rate_limit_seconds: int = 60
    channel_id: str = ""


def load_config(path: str | Path | None = None) -> Config:
    """Load config from a YAML file, falling back to defaults for missing keys."""
    if path is None:
        path = Path("config.yaml")
    else:
        path = Path(path)

    if not path.exists():
        return Config()

    with open(path) as f:
        data = yaml.safe_load(f) or {}

    return Config(
        client_secrets_path=data.get("client_secrets_path", Config.client_secrets_path),
        token_path=data.get("token_path", Config.token_path),
        default_privacy=data.get("default_privacy", Config.default_privacy),
        rate_limit_seconds=data.get("rate_limit_seconds", Config.rate_limit_seconds),
        channel_id=data.get("channel_id", Config.channel_id),
    )


def save_config(config: Config, path: str | Path) -> None:
    """Write config back to a YAML file."""
    data = {
        "client_secrets_path": config.client_secrets_path,
        "token_path": config.token_path,
        "default_privacy": config.default_privacy,
        "rate_limit_seconds": config.rate_limit_seconds,
        "channel_id": config.channel_id,
    }
    with open(path, "w") as f:
        yaml.dump(data, f, default_flow_style=False)
