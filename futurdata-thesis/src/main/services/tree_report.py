"""Supported compatibility path; implementation belongs to exporters.

Existing callers retain the same classes and functions during the transition.
"""

from ..exporters.model import (
    ReportImage as ReportImage,
)
from ..exporters.model import (
    ReportSection as ReportSection,
)
from ..exporters.model import (
    ReportTable as ReportTable,
)
from ..exporters.model import (
    TreeReport as TreeReport,
)
from ..exporters.preparation import (
    display as display,
)
from ..exporters.preparation import (
    prepare_report as prepare_report,
)
from ..exporters.preparation import (
    properties as properties,
)
