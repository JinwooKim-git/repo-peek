"""Pick the report language.

Order: the REPO_PEEK_LANG environment variable (ko or en), then the computer's language
setting (Korean -> ko), otherwise English.
"""
import locale
import os

SUPPORTED = ("ko", "en")


def _norm(value):
    v = (value or "").strip().lower()
    if v.startswith("ko") or v.startswith("korean"):
        return "ko"
    if v.startswith("en") or v.startswith("english"):
        return "en"
    return None


def detect(environ=None, system_locale=None):
    env = os.environ if environ is None else environ
    forced = _norm(env.get("REPO_PEEK_LANG"))
    if forced:
        return forced
    for key in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        if env.get(key):
            return "ko" if _norm(env[key].split(":")[0]) == "ko" else "en"
    if system_locale is None:
        try:
            system_locale = locale.getlocale()[0] or ""
        except (ValueError, TypeError):
            system_locale = ""
        if not system_locale and os.name == "nt":
            try:
                import ctypes
                lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
                system_locale = locale.windows_locale.get(lcid, "")
            except Exception:
                system_locale = ""
    return "ko" if _norm(system_locale) == "ko" else "en"
