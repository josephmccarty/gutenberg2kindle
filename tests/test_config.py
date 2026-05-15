import os
import stat

import pytest

from gutenberg2kindle.config import Config, load, save


def _sample() -> Config:
    return Config(
        kindle_email="me_xxx@kindle.com",
        sender_email="me@example.com",
        smtp_host="smtp.example.com",
        smtp_port=587,
        smtp_user="me@example.com",
        smtp_password="hunter2",
    )


def test_round_trip(tmp_path):
    path = tmp_path / "config.toml"
    cfg = _sample()
    save(cfg, path)
    loaded = load(path)
    assert loaded == cfg


@pytest.mark.skipif(os.name == "nt", reason="No POSIX modes on Windows")
def test_file_permissions_are_0600(tmp_path):
    path = tmp_path / "config.toml"
    save(_sample(), path)
    mode = stat.S_IMODE(path.stat().st_mode)
    assert mode == 0o600


def test_repr_masks_password():
    cfg = _sample()
    rendered = repr(cfg)
    assert "hunter2" not in rendered
    assert "***" in rendered


def test_load_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        load(tmp_path / "does-not-exist.toml")


def test_load_ignores_unknown_keys(tmp_path):
    path = tmp_path / "config.toml"
    path.write_text(
        'kindle_email = "x@kindle.com"\n'
        'sender_email = "y@example.com"\n'
        'mystery_key = "ignored"\n',
        encoding="utf-8",
    )
    cfg = load(path)
    assert cfg.kindle_email == "x@kindle.com"
    assert cfg.sender_email == "y@example.com"


def test_validate_flags_missing_fields():
    cfg = Config()
    errors = cfg.validate()
    assert any("kindle_email" in e for e in errors)
    assert any("sender_email" in e for e in errors)
    assert any("smtp_password" in e for e in errors)


def test_validate_passes_for_complete_config():
    assert _sample().validate() == []
