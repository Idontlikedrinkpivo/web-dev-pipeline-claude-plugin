"""dev-pipeline: find what looks like a secret in the user's message — by its shape, never echoing it.

Reads the UserPromptSubmit hook input (JSON on stdin, its `prompt` field) and, when a shape below matches, prints the
hook output that adds one instruction for the model: the kinds found, never the values (pipeline → Secrets). Prints
nothing otherwise. Python 3.9+, standard library only; never fails the session.

SHAPES, kinds() and random_looking() are shared with pipeline/scripts/save_patch.py, which reads code and reports and
on a match keeps a patch off GitHub or stops a push. What message_kinds() adds is for the user's message only — a short
password after «пароль:» or «password=», a long run of mixed-case letters with no digit: test code and documents are
full of such values, and here a false match costs one extra line in the chat.
"""
from __future__ import annotations

import json
import re
import sys

SHAPES = [  # (kind, the variable name it usually lives in, pattern)
    ("ключ Anthropic", "ANTHROPIC_API_KEY", r"\bsk-ant-[A-Za-z0-9_-]{20,}"),
    ("ключ OpenAI", "OPENAI_API_KEY", r"\bsk-(?!ant-)(?:proj-)?[A-Za-z0-9_-]{32,}"),
    ("ключ Stripe", "STRIPE_SECRET_KEY", r"\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}"),
    ("токен GitHub", "GITHUB_TOKEN", r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{22,})"),
    ("ключ AWS", "AWS_ACCESS_KEY_ID", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("ключ Google", "GOOGLE_API_KEY", r"\b(?:AIza[0-9A-Za-z_-]{35}|ya29\.[0-9A-Za-z_-]{20,})"),
    ("токен Slack", "SLACK_BOT_TOKEN", r"\bxox[abprs]-[0-9A-Za-z-]{10,}"),
    ("токен Telegram-бота", "TELEGRAM_BOT_TOKEN", r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b"),
    ("токен Figma", "FIGMA_TOKEN", r"\bfigd_[A-Za-z0-9_-]{20,}"),
    ("токен Яндекса", "YANDEX_OAUTH_TOKEN", r"\by0_[A-Za-z0-9_-]{30,}"),
    ("JWT", "JWT_SECRET", r"(?<![\w-])eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    ("строка подключения с паролем", "DATABASE_URL", r"\b[a-z][a-z0-9+.-]{1,20}://[^\s:/@]+:[^\s@/]{3,}@[^\s/]+"),
    ("закрытый ключ", "PRIVATE_KEY", r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    # a long random-looking value right after a word that names a secret; a rule about passwords
    # («пароль не короче 8 символов») has no such value and does not match
    ("ключ или пароль", "<ИМЯ>_SECRET",
     r"(?i)(?:key|token|secret|password|passwd|ключ|токен|секрет|пароль)[^\n]{0,20}?[:=\s]"
     r"([A-Za-z0-9+/_=-]{24,})"),
]


def random_looking(value: str) -> bool:
    """A part of eight or more with letters and digits mixed — a path, a branch or a file name («docs/token-rules/v2»)
    has words and numbers apart, or a short number after a word."""
    parts = [p for p in re.split(r"[/_+=-]+", value) if re.search(r"\d", p) and re.search(r"[A-Za-z]", p)]
    return any(len(p) >= 8 and not re.fullmatch(r"[A-Za-z]+\d{1,3}", p) for p in parts)


def kinds(text: str) -> list:
    found = []
    for kind, var, rx in SHAPES[:-1]:
        if re.search(rx, text) and (kind, var) not in found:
            found.append((kind, var))
    kind, var, rx = SHAPES[-1]  # the generic shape only when no named one explains the message
    return found or ([(kind, var)] if any(random_looking(m.group(1)) for m in re.finditer(rx, text)) else [])


# the value right after a word that names a password: «пароль от базы: …», "password": "…", DB_PASSWORD=…
# (bounded repeats and the look-behind keep the search fast on a long paste)
SHORT = re.compile(
    r"""(?i)(?:парол\w{0,4}(?:[ \t]+[^\s:=]{1,20}){0,7}?
          |(?<![a-z0-9_])(?:[a-z0-9_]*(?:password|passwd|_pass|_pwd)|pass|pwd)(?:[ \t]+(?:for|of|to)[ \t][^\n:=]{1,30})?)
        ["'`*]{0,3}(?:[ \t]*[:=][ \t*]*(?:\r?\n[ \t]*)?|[ \t]+[—–][ \t]+)["'`«“(]{0,2}
        ([^\s"'`«»“”]{1,200})""", re.VERBOSE)
NOT_PASSWORD = [  # each with a letter and a digit or three kinds of characters, and still not a password
    r"[$%].*",                                                      # $DB_PASSWORD, %DB_PASSWORD%
    r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+",                             # process.env.DB_PASSWORD, form.password
    r"[A-Z0-9]+(?:_[A-Z0-9]+)+",                                    # the name of a variable
    r"[A-ZА-ЯЁ]{1,6}-\d+(?:[.–-].*)?",                              # NFR-12, TC-3.1
    r"(?i)(?:argon2(?:id|i|d)?|bcrypt|scrypt|pbkdf2|sha-?\d{1,3}|md5|[hrep]s(?:256|384|512)|aes-?\d{3}|base64|utf-?8"
    r"|ed25519|oauth2|tlsv?1|n?varchar\d*)(?:[-_+:.].*)?",                   # an algorithm or a column type
    r"v?\d+(?:\.\d+)+\S*",                                          # a version
    r"[a-z_]+(?:\|[a-z_]+(?::\S*)?)+",                              # required|min:8
    r"[\w.-]*(?:/[\w.-]*)+",                                        # a path
    r"\d+(?:[-–][^\W\d_]+|[а-яё]{3,})",                              # «8-значный», «8символов»
    r"(?i).*(?:change.?me|your.?pass|example|placeholder|replace.?me|пример).*|[*•xх.]{3,}\d*",  # a placeholder
]


def password_like(value: str) -> bool:
    """Short values are judged by the characters: a letter with a digit, or three kinds of the four. A call and «<пароль>»
    carry a bracket."""
    if not 6 <= len(value) <= 64 or re.search(r"[\\()\[\]{}<>]", value):
        return False
    if any(re.fullmatch(rx, value) for rx in NOT_PASSWORD):
        return False
    if re.search(r"\d", value) and re.search(r"[^\W\d_]", value):
        return True
    inner = value.strip("!?")   # «Required!» ends a sentence
    return sum(map(bool, (re.search(r"[a-zа-яё]", inner), re.search(r"[A-ZА-ЯЁ]", inner), re.search(r"\d", inner),
                          re.search(r"[^\w.,:;|=~+*…—–’-]", inner)))) >= 3


def scrambled(value: str) -> bool:
    """Letters only, the case changing every couple of letters. A camelCase name has longer words, and one capital
    before each."""
    runs = re.findall(r"[a-z]+|[A-Z]+", value)
    return value.isalpha() and len(value) / len(runs) < 2.5 and sum(r.isupper() and len(r) > 1 for r in runs) >= 2


def message_kinds(text: str) -> list:
    """kinds() plus what only a chat message is checked for."""
    found = kinds(text)
    kind, var, rx = SHAPES[-1]
    if not found and any(scrambled(m.group(1)) for m in re.finditer(rx, text)):
        found = [(kind, var)]
    if (kind, var) not in found:   # the same value, already named
        for m in SHORT.finditer(text):
            value = m.group(1).rstrip(".,;:")
            if password_like(value) and not any(re.search(shape, value) for _, _, shape in SHAPES[:-1]):
                return found + [("пароль", "<ИМЯ>_PASSWORD")]
    return found


def main() -> None:
    try:
        prompt = str(json.load(sys.stdin).get("prompt") or "")
    except (ValueError, AttributeError):
        return
    hits = message_kinds(prompt)
    if not hits:
        return
    names = "; ".join(f"{k} → {v}" for k, v in hits)
    note = ("dev-pipeline: the user's message contains what looks like a secret (" + names + "; the values are not "
            "repeated here). Never repeat, quote or store the value — not in a document, an agent's packet, a commit, "
            "a progress file, a command you run or your reply. Refer to it by its variable name; where the project "
            "needs it, the config schema gets an entry marked secret (env:doc then lists the name, empty, in "
            "`.env.example`) and the user writes the value into the git-ignored `.env.<stand>.local` themselves. Tell the user in one plain Russian line that the value was not saved, and "
            "that it is worth revoking and issuing a new one, since it has been in the chat (pipeline → Secrets). "
            "Then go on with what they asked.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": note}},
                     ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:  # a broken scan must never block the user's message
        pass
