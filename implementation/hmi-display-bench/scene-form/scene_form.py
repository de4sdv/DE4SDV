"""The scene file form of the HMI display's first look: load, validate and the one canonical writer.

Stub of the red step: the names exist, the behaviour does not yet.
"""

from __future__ import annotations


class SceneFormError(ValueError):
    """The one exception type of every refusal of the form."""


def validate(document: object) -> None:
    raise NotImplementedError("validate")


def load(path: object) -> dict:
    raise NotImplementedError("load")


def dump(document: object) -> str:
    raise NotImplementedError("dump")
