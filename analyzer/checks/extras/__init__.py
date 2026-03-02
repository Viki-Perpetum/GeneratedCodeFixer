"""Extra checkers — optional checks beyond the core and NIS2 categories."""
from ..base import BaseChecker
from .microsoft_sso import MicrosoftSsoChecker

__all__ = [
    "MicrosoftSsoChecker",
]
