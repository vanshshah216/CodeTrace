"""Static analysis of a codebase, from UI to database, with evidence for every link."""

from . import keys  # noqa: F401 - first, so that the AI keys have left the environment before anything else runs
from .analyze import analyze_directory
from .model import Project

__all__ = ["Project", "analyze_directory"]
