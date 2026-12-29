from __future__ import annotations


class Problem(Exception):
    """Something the user can understand. The text is shown to them."""

    def __init__(self, status: int, text: str):
        super().__init__(text)
        self.status, self.text = status, text


class NotFound(Problem):
    """Also for things that belong to somebody else."""

    def __init__(self, text: str = "This doesn't exist, or it isn't yours."):
        super().__init__(404, text)
