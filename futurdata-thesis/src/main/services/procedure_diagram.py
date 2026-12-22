"""Supported compatibility path; implementation belongs to exporters.

Existing callers retain the same classes and functions during the transition.
"""

from ..exporters.diagrams import (
    diagram_bytes as diagram_bytes,
)
