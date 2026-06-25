from __future__ import annotations

import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:
    def load_dotenv() -> bool:
        return False

ASSESSMENT_NUMBER = "+18054398008"


class ConfigError(RuntimeError):
    """Raised when runtime configuration is missing or unsafe."""


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    openai_realtime_model: str
    openai_voice: str
    transcription_model: str
    eval_model: str
    twilio_account_sid: str
    twilio_auth_token: str
    twilio_from_number: str
    public_base_url: str
    public_ws_url: str
    test_number: str
    call_pause_seconds: int


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise ConfigError(f"Missing required environment variable: {name}")
    return value


def get_settings() -> Settings:
    load_dotenv()

    test_number = os.getenv("TEST_NUMBER", ASSESSMENT_NUMBER).strip()
    if test_number != ASSESSMENT_NUMBER:
        raise ConfigError(
            f"Safety guard failed: TEST_NUMBER must be {ASSESSMENT_NUMBER}, got {test_number!r}"
        )

    try:
        pause_seconds = int(os.getenv("CALL_PAUSE_SECONDS", "210"))
    except ValueError as exc:
        raise ConfigError("CALL_PAUSE_SECONDS must be an integer") from exc

    return Settings(
        openai_api_key=_required("OPENAI_API_KEY"),
        openai_realtime_model=os.getenv("OPENAI_REALTIME_MODEL", "gpt-realtime-2"),
        openai_voice=os.getenv("OPENAI_VOICE", "marin"),
        transcription_model=os.getenv("TRANSCRIPTION_MODEL", "gpt-4o-mini-transcribe"),
        eval_model=os.getenv("EVAL_MODEL", "gpt-5.4-mini"),
        twilio_account_sid=_required("TWILIO_ACCOUNT_SID"),
        twilio_auth_token=_required("TWILIO_AUTH_TOKEN"),
        twilio_from_number=_required("TWILIO_FROM_NUMBER"),
        public_base_url=_required("PUBLIC_BASE_URL").rstrip("/"),
        public_ws_url=_required("PUBLIC_WS_URL").rstrip("/"),
        test_number=test_number,
        call_pause_seconds=pause_seconds,
    )
