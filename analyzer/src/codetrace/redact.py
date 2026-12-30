"""Take passwords, keys and e-mail addresses out of source code before any of it leaves this computer.

It is better to remove too much than too little: a removed word costs a detail, a missed key can cost an account.
"""

from __future__ import annotations

import re
from collections.abc import Iterator

REMOVED = "[removed]"

# Formats that are secret wherever they stand.
KNOWN = re.compile(
    r"""-----BEGIN[ A-Z]*PRIVATE\ KEY-----.*?(?:-----END[ A-Z]*PRIVATE\ KEY-----|\Z)
    | \b(?:AKIA|ASIA)[0-9A-Z]{16}\b                                     # Amazon
    | \bgh[pousr]_\w{20,} | \bgithub_pat_\w{20,} | \bglpat-[\w-]{16,}   # GitHub, GitLab
    | \bxox[abeoprs]-[\w-]{10,}                                         # Slack
    | \b(?:[prs]k|rzp)_(?:live|test)_\w{8,} | \bwhsec_\w{8,}            # Stripe, Razorpay
    | \bAIza[\w-]{30,}                                                  # Google
    | \bsk-[\w-]{16,} | \bgsk_\w{20,} | \bhf_\w{20,}                    # AI services
    | \bnpm_\w{30,} | \bpypi-[\w-]{20,}
    | \bSG\.[\w-]{10,100}\.[\w-]{10,}                                   # SendGrid
    | \b\d{8,10}:AA[\w-]{30,}                                           # Telegram
    | \beyJ[\w-]{8,1000}\.[\w-]{8,1000}(?:\.[\w-]+)?                    # login tokens (JWT)
    | (?<=://)[^\s/@"'`<>]{1,300}(?=@)                                  # https://name:password@host
    | \b[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){0,4}\.[a-z]{2,10}\b  # e-mail
    """,
    re.VERBOSE | re.DOTALL | re.IGNORECASE,
)

LITERAL = re.compile(
    r'''[bfru]{0,2}(?:"""(?:[^"\\]|\\.|"(?!""))*+(?:""")? | \'\'\'(?:[^'\\]|\\.|'(?!\'\'))*+(?:\'\'\')?'''
    r'''| "(?:[^"\\\n]|\\.)*+"? | '(?:[^'\\\n]|\\.)*+'? | `(?:[^`\\]|\\.)*+`?)''',
    re.VERBOSE | re.DOTALL | re.IGNORECASE,
)

NAME = (
    r"(?:passw(?:or)?d|passwd|pwd|passphrase|passcode|pass(?![a-z])|secret|token|credential|authorization|salt|pepper"
    r"|otp(?![a-z])|connection[_-]?string|(?:api|access|private|sign(?:ing)?|encrypt(?:ion)?|auth|master|session)[_-]?key)"
)
# `dbPassword = `, `"secret": `, `password: str = `, `JWT_SECRET || `, `setPassword(`, and an opening bracket or a harmless wrapper.
BEFORE_VALUE = re.compile(
    r"""(?: """ + NAME + r"""[\w$-]{0,60}["'`\]?!]{0,3}\s{0,20}
          (?: :\s{0,5}[\w.<>\[\]|\ ]{1,40}=(?!=) | := | => | [=:] | \)?\s{0,5}(?:[=!]==?|\|\||\?\?|\bor\b) )
        | (?:\bset|\bwith|\.)""" + NAME + r"""\( )
    \s{0,40}(?:(?:new\s)?(?:SecretStr|str|String|Buffer\.from|bytes|\w{0,10}b64decode|of)\(\s{0,20}|[(\[]\s{0,40}){0,2}(?=["'`]|[bfru]{1,2}["'])""",
    re.VERBOSE | re.IGNORECASE,
)
# `os.environ.get("JWT_SECRET", "value")`, `localStorage.setItem("token", "value")`
SECOND_VALUE = re.compile(
    r"(?:get|set|env|config|default|option|argument|field|property)\w{0,30}\s?\(\s{0,20}[\"'`][^\"'`\n]{0,60}" + NAME
    + r"[^\"'`\n]{0,60}[\"'`]\s{0,5},\s{0,20}(?:default\s?=\s?)?(?=[\"'`])",
    re.IGNORECASE,
)
# `"value" === password`, `"value".equals(password)`
AFTER_VALUE = re.compile(r"(?:\s{0,5}[=!]==?\s{0,5}|\.equals\w{0,20}\(\s{0,5})[\w.$]{0,60}" + NAME, re.IGNORECASE)
# Calls whose arguments hold a secret: anywhere, or after the first argument.
SECRET_CALL = re.compile(
    r"\b(?:(?P<any>cookieParser|setSigningKey|signWith|verifyWith|HMAC\d{0,3}|Fernet)"
    r"|sign|verify|encode|decode|createHmac|createCipher\w{0,10}|createDecipher\w{0,10}|hmac\.new|encrypt|decrypt|Sequelize|getConnection"
    r"|createConnection|connect|login)\s?\("
)
PART = re.compile(LITERAL.pattern + r"| (?P<sign>[()\[\]{},]) | \w+", re.VERBOSE | re.DOTALL | re.IGNORECASE)
# `password is hunter2`, `password=hunter2`: no quotes, as in a comment or a typed answer.
UNQUOTED = re.compile(NAME + r"[\w$-]{0,60}\s{0,3}(?:=|:|\bis\b)\s{0,3}(?P<value>[^\s\"'`(){}\[\];,]{6,200}+)(?!\()", re.IGNORECASE)

# In a command: `--password hunter2`, `["--token", "value"]`, `-u name:hunter2`, `mysql -phunter2`.
OPTION = re.compile(
    r"(?:(?<![\w-])--[\w-]{0,30}?" + NAME + r"(?:=|\s{1,3}|[\"'`]\s{0,5},\s{0,5})[\"'`]?"
    r"|(?<![\w-])(?:-u|--user(?:name)?)(?:=|\s{0,3})[\"'`]?[a-z_][\w.@-]{0,60}:"
    r"|\b(?:mysql|mysqldump|mysqladmin|mariadb)\s[^\n|;&]{0,200}?\s-p)"
    r"(?P<value>[^\s\"'`$<>{}()\[\];,|&%=-][^\s\"'`;,|&()]{3,200}+)", re.IGNORECASE)

PIECE = re.compile(r"[\w+/=.:$-]{20,}")

HARMLESS = re.compile(
    r"""\s*(?: bearer|basic|token|string|text               # a kind of value, not a value
    | \d+\s?(?:ms|s|m|h|d|w|y|sec\w*|min\w*|hours?|days?|weeks?)       # how long a login lasts
    | (?:hs|rs|es|ps)\d{3} | sha-?\d+ | md5 | bcrypt | aes-[\w-]+ | utf-?8 | hex | base64\w* | ascii | latin-?1
    | \d\d? | (?:/[a-z_-]{1,30})+/?                                  # `/api/token`
    | \[removed\] )?\s*""",
    re.VERBOSE | re.IGNORECASE,
)
FILLED_IN = re.compile(r"\$\{[^{}]*\}|\{\{?[^{}]*\}\}?|<[^<>]*>|%s|%\(\w*\)s")  # `${token}`: a name, not a value


def redact(text: str) -> tuple[str, int]:
    """The text without its secrets, and how many were removed. Every line keeps its number."""
    random = [m.span() for m in PIECE.finditer(text) if _looks_random(m[0])]
    options = [m.span("value") for m in OPTION.finditer(text)]
    spans = sorted([m.span() for m in KNOWN.finditer(text)] + options + list(_literals(text)) + list(_unquoted(text)) + random)
    parts, position, count = [], 0, 0
    for start, end in spans:
        if end <= position:
            continue
        start = max(start, position)
        if text[start:end].strip() in ("", REMOVED):
            continue
        parts += [text[position:start], REMOVED, "\n" * text.count("\n", start, end)]
        position, count = end, count + 1
    return "".join([*parts, text[position:]]), count


def excerpt(source: str, first: int, last: int) -> str:
    """Numbered lines of a file. The whole file is cleaned first, because a secret can start above these lines."""
    lines = redact(source)[0].split("\n")
    return "\n".join(f"{number:>5}  {lines[number - 1]}" for number in range(max(first, 1), min(last, len(lines)) + 1))


def _literals(text: str) -> Iterator[tuple[int, int]]:
    """Where the values of quoted secrets are, without the quotes."""
    done = 0
    for before in _in_order(text, BEFORE_VALUE, SECOND_VALUE):
        position = before.end()
        gap = re.compile(r"\s{0,60}[+,]?\s{0,60}" if before[0].rstrip().endswith("[") else r"\s{0,60}\+?\s{0,60}")
        while position >= done and (literal := LITERAL.match(text, position)):  # "a" + "b" is one secret
            yield from _inside(literal)
            done = position = literal.end()
            position = gap.match(text, position).end()
    for literal in LITERAL.finditer(text):
        if AFTER_VALUE.match(text, literal.end()):
            yield from _inside(literal)
    for call in SECRET_CALL.finditer(text):
        depth, argument = 1, 0
        for number, part in enumerate(PART.finditer(text, call.end())):
            sign = part["sign"]
            if not sign:
                if depth == 1 and (argument or call["any"]) and part[0][-1:] in "\"'`":
                    yield from _inside(part)
            elif sign == ",":
                argument += depth == 1
            else:
                depth += 1 if sign in "([{" else -1
            if not depth or number > 60:
                break


def _in_order(text: str, *patterns: re.Pattern) -> list[re.Match]:
    return sorted((m for p in patterns for m in p.finditer(text)), key=lambda m: m.end())


def _quotes(literal: re.Match) -> tuple[int, int]:
    """How long the opening part of a literal is, and the closing part. The closing part can be missing."""
    text = literal[0]
    prefix = len(text) - len(text.lstrip("bfruBFRU"))
    mark = text[prefix : prefix + 3] if text[prefix : prefix + 3] in ('"""', "'''") else text[prefix]
    closed = len(text) >= prefix + 2 * len(mark) and text.endswith(mark)
    return prefix + len(mark), len(mark) if closed else 0


def _value(literal: re.Match) -> str:
    start, end = _quotes(literal)
    return literal[0][start : len(literal[0]) - end]


def _inside(literal: re.Match) -> Iterator[tuple[int, int]]:
    if not HARMLESS.fullmatch(FILLED_IN.sub("", _value(literal))):
        start, end = _quotes(literal)
        yield literal.start() + start, literal.end() - end


def _unquoted(text: str) -> Iterator[tuple[int, int]]:
    for found in UNQUOTED.finditer(text):
        value = found["value"]
        code = re.fullmatch(r"[A-Za-z_$][\w$]*(?:\.[\w$]+)+", value)  # `settings.PASSWORD2`
        if re.search(r"\d", value) and re.search(r"[A-Za-z]", value) and not code:
            yield found.span("value")


def _looks_random(piece: str) -> bool:
    """`9f86d081884c7d659a2feaa0c55ad015` or `x7Kp2QmZ…`: nobody writes that by hand."""
    if re.fullmatch(r"[A-Za-z0-9+/]{40,}={0,2}", piece) and len(re.findall(r"\d", piece)) > 2 and not piece.startswith("/"):
        return True
    for part in re.split(r"[/.:=$]", piece):
        digits = len(re.findall(r"\d", part))
        if re.fullmatch(r"[0-9a-fA-F]{32,}", part) and digits > 5:
            return True
        # A key changes often between letters, capitals and digits. `uint8ArrayToBase64String` has longer pieces.
        pieces = re.findall(r"[A-Z]?[a-z]+|[A-Z]+|\d+", part)
        longest = 4 if re.fullmatch(r"[a-z\d]+|[A-Z\d]+", part) else 3
        if len(part) >= 20 and digits and len(part) < longest * len(pieces):
            return True
    return False
