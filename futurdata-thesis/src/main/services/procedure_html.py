"""Supported compatibility path; implementation belongs to exporters.

Existing callers retain the same classes and functions during the transition.
"""

from ..exporters.html import (
    EXTENSIONS as EXTENSIONS,
)
from ..exporters.html import (
    EXTRA_STYLES as EXTRA_STYLES,
)
from ..exporters.html import (
    html_guide as html_guide,
)
from ..exporters.html import (
    payload as payload,
)
