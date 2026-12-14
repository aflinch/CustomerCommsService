"""Minimal ``{{ var }}`` template rendering."""

from __future__ import annotations

import re

_PLACEHOLDER = re.compile(r"{{\s*(\w+)\s*}}")


class MissingVariableError(ValueError):
    """Raised when a template references a variable that was not supplied."""

    def __init__(self, variable: str) -> None:
        self.variable = variable
        super().__init__(f"Missing template variable: {variable}")


def render(template: str, variables: dict[str, str]) -> str:
    """Render ``{{ var }}`` placeholders in ``template`` from ``variables``."""

    def _replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in variables:
            raise MissingVariableError(key)
        return str(variables[key])

    return _PLACEHOLDER.sub(_replace, template)
