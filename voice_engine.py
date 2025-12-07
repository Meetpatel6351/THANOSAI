"""
Voice engine for Thanos AI.

Features:
- macOS TTS via `say` (prints on other platforms)
- Noise-handled speech recognition
- Wake word support ("Hey Thanos")
- Voice command parsing for mode switching and routing hints
"""
import os
import platform
import threading
from typing import Callable, Dict, Optional, Tuple

import speech_recognition as sr

# Shared recognizer to avoid reinitialization
_recognizer = sr.Recognizer()


# ---------------------------------------------------------------------------
# TTS
# ---------------------------------------------------------------------------
def say(text: str) -> None:
    """
    Text-to-speech using macOS `say`. Falls back to printing elsewhere.
    """
    message = (text or "").strip()
    if not message:
        return
    if platform.system() == "Darwin":
        exit_code = os.system(f"say '{message}'")
        if exit_code != 0:
            print(message)
    else:
        print(message)


# ---------------------------------------------------------------------------
# STT
# ---------------------------------------------------------------------------
def listen_once(
    timeout: int = 8,
    phrase_time_limit: int = 16,
    language: str = "en-US",
    wake_word: str = "hey thanos",
) -> Tuple[str, str]:
    """
    Capture a single utterance. Returns (text, status) where status is
    one of: 'ok', 'timeout', 'empty', 'error'. If wake_word is set, text
    is only returned when the wake word is present.
    """
    try:
        with sr.Microphone() as source:
            _recognizer.dynamic_energy_threshold = True
            _recognizer.pause_threshold = 0.8
            _recognizer.phrase_threshold = 0.3
            _recognizer.non_speaking_duration = 0.4
            _recognizer.adjust_for_ambient_noise(source, duration=0.6)
            audio = _recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_time_limit)
        query = _recognizer.recognize_google(audio, language=language)
        text = query.strip().lower()
        if wake_word and wake_word not in text:
            return "", "empty"
        cleaned = text.replace(wake_word, "", 1).strip()
        return (cleaned or text, "ok") if text else ("", "empty")
    except sr.WaitTimeoutError:
        return "", "timeout"
    except sr.UnknownValueError:
        return "", "empty"
    except Exception:
        return "", "error"


def hands_free_loop(
    on_text: Callable[[str], None],
    stop_event: Optional[threading.Event] = None,
    wake_word: str = "hey thanos",
    language: str = "en-US",
) -> None:
    """
    Continuously listens and invokes on_text when wake_word is present.
    """
    if stop_event is None:
        stop_event = threading.Event()
    while not stop_event.is_set():
        text, status = listen_once(language=language, wake_word=wake_word)
        if status in {"timeout", "empty"}:
            continue
        if text:
            on_text(text)
        stop_event.wait(0.5)


# ---------------------------------------------------------------------------
# Voice command parsing
# ---------------------------------------------------------------------------
def parse_voice_command(text: str) -> Dict[str, str]:
    """
    Inspect recognized text for mode switching or routing hints.
    Returns a dict with keys:
    - action: 'mode'|'query'|'none'
    - value: mode name when action == 'mode', otherwise the query text.
    """
    lowered = (text or "").lower()
    mode_map = {
        "professional": "professional",
        "pro": "professional",
        "friendly": "friendly",
        "casual": "friendly",
        "thanos": "thanos",
    }
    if "switch to" in lowered and "mode" in lowered:
        for key, mode in mode_map.items():
            if key in lowered:
                return {"action": "mode", "value": mode}
    return {"action": "query", "value": text.strip()}


# Legacy compatibility alias
def takeCommand(timeout: int = 8, phrase_time_limit: int = 16, language: str = "en-US") -> str:
    text, status = listen_once(timeout=timeout, phrase_time_limit=phrase_time_limit, language=language)
    return text if status == "ok" else ""
