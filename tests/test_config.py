from pathlib import Path

from yt_upload.config import Config, load_config


def test_load_valid_config(tmp_path):
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(
        "client_secrets_path: my_secret.json\n"
        "token_path: my_token.json\n"
        "default_privacy: unlisted\n"
        "rate_limit_seconds: 30\n"
    )
    cfg = load_config(cfg_file)
    assert cfg.client_secrets_path == "my_secret.json"
    assert cfg.token_path == "my_token.json"
    assert cfg.default_privacy == "unlisted"
    assert cfg.rate_limit_seconds == 30


def test_load_partial_config_applies_defaults(tmp_path):
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text("client_secrets_path: custom.json\n")
    cfg = load_config(cfg_file)
    assert cfg.client_secrets_path == "custom.json"
    assert cfg.token_path == "token.json"
    assert cfg.default_privacy == "private"
    assert cfg.rate_limit_seconds == 60


def test_load_missing_file_returns_defaults(tmp_path):
    cfg = load_config(tmp_path / "nonexistent.yaml")
    assert cfg == Config()


def test_load_empty_file_returns_defaults(tmp_path):
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text("")
    cfg = load_config(cfg_file)
    assert cfg == Config()
