"""The course: chapters and lessons that are put together for one project.

The teaching texts are written by hand, in the Markdown files of this folder. What they are connected with comes from the map of the project.
Nothing here is written by an AI, so a lesson can't invent a file, a feature or a reason. Each block says how sure it is:

    code     proven by the project, with the lines
    words    what the author wrote in a README, on slides or on the page about decisions
    general  true for everybody who uses this idea
    better   a possible improvement
    you      only the author can know it
"""

from .build import Course, Material
from .texts import TEXTS, Check, Text

__all__ = ["TEXTS", "Check", "Course", "Material", "Text"]
