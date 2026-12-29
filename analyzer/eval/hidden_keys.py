"""How many random keys does the secret removal miss? Run: python eval/hidden_keys.py"""

import base64
import random
import string
import uuid

from codetrace.redact import redact

TRIES = 3000
rng = random.Random(7)
MIXED = string.ascii_letters + string.digits
LOWER = string.ascii_lowercase + string.digits


def pick(characters: str, count: int) -> str:
    return "".join(rng.choice(characters) for _ in range(count))


KEYS = {
    "letters and digits, 16": lambda: pick(MIXED, 16),
    "letters and digits, 20": lambda: pick(MIXED, 20),
    "letters and digits, 32": lambda: pick(MIXED, 32),
    "small letters and digits, 32": lambda: pick(LOWER, 32),
    "hex, 32": lambda: pick("0123456789abcdef", 32),
    "base64, 32 bytes": lambda: base64.b64encode(rng.randbytes(32)).decode(),
    "base64 for links, 32 bytes": lambda: base64.urlsafe_b64encode(rng.randbytes(32)).decode().rstrip("="),
    "UUID": lambda: str(uuid.UUID(bytes=rng.randbytes(16))),
    "only letters, 32": lambda: pick(string.ascii_letters, 32),
    "with signs, 20": lambda: pick(MIXED + "!#%&*", 20),
}
PLACES = {
    "no hint": ["const x = '{}';", 'call(a, "{}")', "// {}", "f(`{}`)", "url = 'https://api.example.com/a?b={}'"],
    "named in code": ["const dbPassword = '{}';", "os.environ.get('SECRET_KEY', '{}')", "jwt.sign(payload, '{}')", 'apiKey: "{}",'],
    "named in a comment": ["# password: {}", "// the token is {}"],
}

print(f"{'missed':<30}" + "".join(f"{place:>20}" for place in PLACES))
for shape, make in KEYS.items():
    row = ""
    for places in PLACES.values():
        keys = [make() for _ in range(TRIES)]
        missed = sum(key in redact(places[i % len(places)].format(key))[0] for i, key in enumerate(keys))
        row += f"{missed / TRIES:>20.1%}"
    print(f"{shape:<30}{row}")
