"""
AI engine for Thanos AI.

Provides task-specific generators, personality-aware prompting, intent routing,
model fallback handling, and lightweight web search.
"""
"""
AI engine for Thanos AI.

Provides task-specific generators, personality-aware prompting, intent routing,
model fallback handling, and lightweight web search.
"""
import logging
import os
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from dotenv import load_dotenv

try:
    import google.generativeai as genai
except Exception:  # pragma: no cover - optional dependency
    genai = None

try:
    import requests
except Exception:  # pragma: no cover - optional dependency
    requests = None

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
# Load environment variables from .env so GEMINI_API_KEY and GEMINI_MODEL are available.
load_dotenv()

SUPPORTED_MODELS = ["gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash-lite"]
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
FALLBACK_MODEL = "gemini-2.0-flash-lite"
DEFAULT_MODEL = MODEL_NAME if MODEL_NAME in SUPPORTED_MODELS else SUPPORTED_MODELS[0]

PERSONALITIES = {
    "professional": (
        "You are Thanos AI in professional mode. You speak clearly, concisely, and formally. "
        "You prioritize accuracy, structure, and actionability."
    ),
    "friendly": (
        "You are Thanos AI in friendly mode. You are warm, casual, and helpful. "
        "You keep explanations approachable and encouraging."
    ),
    "thanos": (
        "You are Thanos AI in Thanos mode. You are mildly sarcastic, dramatic, with MCU-flavored gravitas. "
        "You stay respectful and appropriate, with subtle humor and confidence. 😏"
    ),
}

INTENT_KEYWORDS = {
    "email": ["email", "mail", "inbox", "send an email"],
    "resume_bullet": ["bullet", "resume bullet", "achievements"],
    "cover_letter": ["cover letter"],
    "summary": ["summarize", "summary", "tl;dr"],
    "translate": ["translate", "in french", "in spanish", "in german", "to chinese", "to hindi"],
    "code": ["code", "program", "script", "function", "api client", "automation"],
    "explain_code": ["explain code", "explain this code", "what does this code do"],
    "fix_grammar": ["fix grammar", "correct", "clean writing", "polish", "proofread"],
    "brainstorm": ["ideas", "brainstorm", "suggestions", "concepts"],
    "search": ["search", "look up", "who is", "what is", "find info"],
    "report": ["report", "analysis"],
    "slides": ["slides", "slide deck", "presentation points"],
    "steps": ["steps", "how to", "instructions", "guide"],
    "joke": ["joke", "funny", "humor"],
}

_model_cache: Dict[str, Any] = {}
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------
def list_supported_models() -> List[str]:
    """Return a list of usable model names for the UI."""
    return SUPPORTED_MODELS.copy()


def _has_gemini() -> bool:
    return bool(genai) and bool(os.getenv("GEMINI_API_KEY"))


def _get_model(model_name: Optional[str] = None) -> Tuple[Any, str]:
    """
    Return (model, effective_model_name). Falls back to the lite model if needed.
    """
    if not _has_gemini():
        raise RuntimeError("Gemini is not configured; set GEMINI_API_KEY to enable model responses.")

    desired = model_name or DEFAULT_MODEL
    if desired in _model_cache:
        return _model_cache[desired], desired

    genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

    def _build(name: str) -> Any:
        model = genai.GenerativeModel(name)
        _model_cache[name] = model
        return model

    try:
        model = _build(desired)
        return model, desired
    except Exception as exc:  # pragma: no cover - remote dependency
        logging.warning("Failed to load model %s (%s), trying fallback %s", desired, exc, FALLBACK_MODEL)
        try:
            model = _build(FALLBACK_MODEL)
            _model_cache[desired] = model  # reuse fallback for desired key
            return model, FALLBACK_MODEL
        except Exception as fallback_exc:
            raise RuntimeError(f"Failed to load {desired} and fallback {FALLBACK_MODEL}: {fallback_exc}") from exc


def _fallback(prompt: str) -> str:
    """Local deterministic fallback when Gemini is unavailable."""
    base = prompt.strip().split("\n")[0]
    return (
        "Gemini API key not set; providing an offline draft instead.\n"
        f"Prompt: {base}\n"
        "- Outline the key points.\n"
        "- Expand details once connectivity is available.\n"
    )


def _persona_prefix(mode: str) -> str:
    return PERSONALITIES.get(mode, PERSONALITIES["professional"])


def _call_model(prompt: str, model_name: Optional[str] = None, mode: str = "professional") -> str:
    prompt = (prompt or "").strip()
    if not prompt:
        return "I need something to work with—please provide more detail."

    if not _has_gemini():
        # If the key is missing, provide an offline draft instead of stopping the flow.
        return _fallback(prompt)

    desired = model_name or DEFAULT_MODEL
    fallback_note = ""

    try:
        model, effective = _get_model(model_name)
        if effective != desired:
            fallback_note = f"(Using fallback {effective}.)\n"
        result = model.generate_content(prompt)
        text = (result.text or "").strip() if result else ""
        body = text or "I could not generate a response. Try rephrasing."
        return f"{fallback_note}{body}".strip()
    except Exception as exc:  # pragma: no cover - defensive catch
        return f"I hit a snag while thinking: {exc}"


def _build_prompt(mode: str, body: str) -> str:
    return f"{_persona_prefix(mode)}\n{body}"


# ---------------------------------------------------------------------------
# Generators
# ---------------------------------------------------------------------------
def generate_email(topic: str, tone: str, model_name: Optional[str] = None, mode: str = "professional") -> str:
    prompt = _build_prompt(
        mode,
        f"Write an email in a {tone} tone about: {topic}. Include subject, greeting, concise body, and sign-off.",
    )
    return _call_model(prompt, model_name, mode)


def generate_resume_bullet(points: str, model_name: Optional[str] = None, mode: str = "professional") -> str:
    prompt = _build_prompt(
        mode,
        "Turn these accomplishments into sharp resume bullets with impact, metrics, and active verbs:\n" f"{points}",
    )
    return _call_model(prompt, model_name, mode)


def generate_cover_letter(role: str, company: str, model_name: Optional[str] = None, mode: str = "professional") -> str:
    prompt = _build_prompt(
        mode,
        f"Draft a concise cover letter for the role '{role}' at '{company}'. "
        "Use a tight opening, 2–3 value bullets, and a confident closing.",
    )
    return _call_model(prompt, model_name, mode)


def generate_summary(text: str, model_name: Optional[str] = None, mode: str = "professional") -> str:
    prompt = _build_prompt(mode, f"Summarize the following text into bullets and a one-line takeaway:\n{text}")
    return _call_model(prompt, model_name, mode)


def generate_translation(text: str, target_language: str, model_name: Optional[str] = None, mode: str = "professional") -> str:
    prompt = _build_prompt(mode, f"Translate this text into {target_language} while preserving intent and tone:\n{text}")
    return _call_model(prompt, model_name, mode)


def generate_code(language: str, task: str, model_name: Optional[str] = None, mode: str = "professional") -> str:
    prompt = _build_prompt(
        mode,
        f"Write {language} code for the task below. Use clean, modern style and include brief inline comments if helpful.\nTask: {task}\nReturn fenced code.",
    )
    return _call_model(prompt, model_name, mode)


def explain_code(code: str, model_name: Optional[str] = None, mode: str = "professional") -> str:
    prompt = _build_prompt(
        mode,
        "Explain what this code does, potential pitfalls, and improvements. Provide a concise summary and steps to optimize.\n"
        f"Code:\n{code}",
    )
    return _call_model(prompt, model_name, mode)


def fix_grammar(text: str, model_name: Optional[str] = None, mode: str = "professional") -> str:
    prompt = _build_prompt(
        mode,
        "Correct grammar, clarity, and tone. Return the improved version and a short list of key fixes.\n" f"Text:\n{text}",
    )
    return _call_model(prompt, model_name, mode)


def brainstorm(topic: str, model_name: Optional[str] = None, mode: str = "friendly") -> str:
    prompt = _build_prompt(mode, f"Brainstorm creative, practical ideas about: {topic}. Provide 6-8 options.")
    return _call_model(prompt, model_name, mode)


def generate_report(topic: str, model_name: Optional[str] = None, mode: str = "professional") -> str:
    prompt = _build_prompt(
        mode,
        f"Write a concise report on: {topic}. Include intro, key findings, analysis, recommendations, and conclusion.",
    )
    return _call_model(prompt, model_name, mode)


def generate_slide_points(topic: str, model_name: Optional[str] = None, mode: str = "professional") -> str:
    prompt = _build_prompt(mode, f"Create slide bullet points for a presentation about: {topic}. Keep bullets punchy.")
    return _call_model(prompt, model_name, mode)


def generate_steps(task: str, model_name: Optional[str] = None, mode: str = "professional") -> str:
    prompt = _build_prompt(mode, f"List the step-by-step approach to accomplish: {task}. Keep steps actionable.")
    return _call_model(prompt, model_name, mode)


def generate_joke(model_name: Optional[str] = None, mode: str = "thanos") -> str:
    prompt = _build_prompt(
        mode,
        "Tell a short, light joke. If in Thanos mode, make it dramatic but tasteful and respectful. Keep it 2-3 lines.",
    )
    return _call_model(prompt, model_name, mode)


def search_web(query: str, model_name: Optional[str] = None, mode: str = "professional") -> str:
    """Try Wikipedia first; if unavailable, ask the model for a concise answer."""
    wiki = _try_wikipedia(query)
    if wiki:
        return wiki
    prompt = _build_prompt(
        mode,
        f"Provide a concise, factual answer with 3 bullet points and a short summary for: {query}",
    )
    return _call_model(prompt, model_name, mode)


# ---------------------------------------------------------------------------
# Intent routing
# ---------------------------------------------------------------------------
@dataclass
class IntentResult:
    intent: str
    confidence: float
    parameters: Dict[str, str]


def detect_intent(user_text: str) -> IntentResult:
    text = (user_text or "").lower()
    for intent, keywords in INTENT_KEYWORDS.items():
        if any(k in text for k in keywords):
            params: Dict[str, str] = {}
            if intent == "translate":
                match = re.search(r"to ([a-zA-Z]+)", text)
                if match:
                    params["target_language"] = match.group(1)
            return IntentResult(intent=intent, confidence=0.75, parameters=params)
    return IntentResult(intent="general", confidence=0.4, parameters={})


def route_and_generate(user_text: str, mode: str, history: Optional[List[Dict[str, str]]] = None, model_name: Optional[str] = None) -> str:
    history = history or []
    detection = detect_intent(user_text)
    params = detection.parameters
    text = user_text.strip()

    if detection.intent == "email":
        return generate_email(text, tone=mode, model_name=model_name, mode=mode)
    if detection.intent == "resume_bullet":
        return generate_resume_bullet(text, model_name=model_name, mode=mode)
    if detection.intent == "cover_letter":
        return generate_cover_letter(role=text, company="", model_name=model_name, mode=mode)
    if detection.intent == "summary":
        return generate_summary(text, model_name=model_name, mode=mode)
    if detection.intent == "translate":
        target = params.get("target_language", "English")
        return generate_translation(text, target, model_name=model_name, mode=mode)
    if detection.intent == "code":
        language = _guess_language(text)
        return generate_code(language, text, model_name=model_name, mode=mode)
    if detection.intent == "explain_code":
        return explain_code(text, model_name=model_name, mode=mode)
    if detection.intent == "fix_grammar":
        return fix_grammar(text, model_name=model_name, mode=mode)
    if detection.intent == "brainstorm":
        return brainstorm(text, model_name=model_name, mode=mode)
    if detection.intent == "search":
        return search_web(text, model_name=model_name, mode=mode)
    if detection.intent == "report":
        return generate_report(text, model_name=model_name, mode=mode)
    if detection.intent == "slides":
        return generate_slide_points(text, model_name=model_name, mode=mode)
    if detection.intent == "steps":
        return generate_steps(text, model_name=model_name, mode=mode)
    if detection.intent == "joke":
        return generate_joke(model_name=model_name, mode=mode)

    # General chat with light history context
    stitched_history = _render_history(history)
    prompt = _build_prompt(
        mode,
        f"Use the recent context when helpful.\nRecent messages:\n{stitched_history}\nUser: {text}",
    )
    return _call_model(prompt, model_name, mode)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _render_history(history: List[Dict[str, str]]) -> str:
    lines = [f"{item.get('sender', 'User')}: {item.get('text', '')}" for item in history[-6:]]
    return "\n".join(lines)


def _guess_language(text: str) -> str:
    for lang in ["python", "java", "c++", "c", "c#", "javascript", "typescript", "go", "rust", "ruby", "php", "swift"]:
        if lang.lower() in text.lower():
            return lang
    return "python"


def _try_wikipedia(query: str) -> Optional[str]:
    if not requests or not query:
        return None
    try:
        url = "https://en.wikipedia.org/api/rest_v1/page/summary/" + query.replace(" ", "_")
        resp = requests.get(url, timeout=5)
        if resp.status_code != 200:
            return None
        data = resp.json()
        extract = data.get("extract")
        title = data.get("title", "Result")
        if extract:
            return f"{title}\n{extract}"
    except Exception:
        return None
    return None
