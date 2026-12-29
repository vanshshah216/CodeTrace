from ..facts import FileFacts
from . import java, javascript, python

EXTRACTORS = {
    ".py": ("python", python.extract),
    ".js": ("javascript", javascript.extract),
    ".jsx": ("javascript", javascript.extract),
    ".mjs": ("javascript", javascript.extract),
    ".cjs": ("javascript", javascript.extract),
    ".ts": ("typescript", javascript.extract),
    ".tsx": ("typescript", javascript.extract),
    ".java": ("java", java.extract),
}


def extract(path: str, source: bytes) -> FileFacts:
    suffix = path[path.rfind(".") :]
    language, extractor = EXTRACTORS[suffix]
    return extractor(path, source, language)
