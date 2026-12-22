"""Supported compatibility path; implementation belongs to exporters.

Existing callers retain the same classes and functions during the transition.
"""

from ..exporters.office import (
    ProcedurePPTX as ProcedurePPTX,
)
from ..exporters.office import (
    docx_guide as docx_guide,
)
from ..exporters.office import (
    pptx_guide as pptx_guide,
)
