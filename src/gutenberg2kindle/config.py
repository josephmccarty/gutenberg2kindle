"""Configuration: load/save TOML at the OS-appropriate path with 0600 perms."""
from __future__ import annotations

import logging
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path

import platformdirs

log = logging.getLogger(__name__)

APP_NAME = "gutenberg2kindle"


def config_path() -> Path:
    return Path(platformdirs.user_config_dir(APP_NAME)) / "config.toml"


@dataclass
class Config:
    kindle_email: str = ""
    sender_email: str = ""
    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""

    def __repr__(self) -> str:
        d = asdict(self)
        d["smtp_password"] = "***" if d["smtp_password"] else ""
        return f"Config({d!r})"

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not self.kindle_email or "@" not in self.kindle_email:
            errors.append("kindle_email is missing or not an email address")
        if not self.sender_email or "@" not in self.sender_email:
            errors.append("sender_email is missing or not an email address")
        if not self.smtp_host:
            errors.append("smtp_host is missing")
        if not self.smtp_user:
            errors.append("smtp_user is missing")
        if not self.smtp_password:
            errors.append("smtp_password is missing")
        return errors


def _load_tomllib():
    try:
        import tomllib
        return tomllib
    except ImportError:  # Python 3.10
        import tomli as tomllib  # type: ignore
        return tomllib


def load(path: Path | None = None) -> Config:
    path = path or config_path()
    if not path.exists():
        raise FileNotFoundError(
            f"No config file at {path}. Run `gutenberg2kindle config` to create one."
        )
    tomllib = _load_tomllib()
    with open(path, "rb") as f:
        data = tomllib.load(f)
    known = {f.name for f in fields(Config)}
    return Config(**{k: v for k, v in data.items() if k in known})


def save(cfg: Config, path: Path | None = None) -> Path:
    import tomli_w

    path = path or config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    data = asdict(cfg)
    with open(path, "wb") as f:
        tomli_w.dump(data, f)
    try:
        os.chmod(path, 0o600)
    except OSError:
        # Best-effort: Windows doesn't honor POSIX modes.
        pass
    return path
