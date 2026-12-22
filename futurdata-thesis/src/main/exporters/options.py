"""Format/presentation options; no scientific or pathway state."""

from dataclasses import dataclass


@dataclass(frozen=True)
class GuideOptions:
    include_engineering: bool = True
    include_images: bool = True
    include_warnings: bool = True
    include_overview: bool = True
    include_title: bool = True
    include_summary: bool = True
    include_toc: bool = True
    include_tools_summary: bool = True
    include_safety_summary: bool = True
    include_component_details: bool = True
    groups_per_slide: int = 1
    bom_rows_per_slide: int = 9
    start_process: int | None = None
    end_process: int | None = None
    max_processes: int | None = None
    processes_per_page: int | None = None

    def __post_init__(self):
        if not 5 <= self.bom_rows_per_slide <= 12:
            raise ValueError("Inventory rows per slide must be 5–12")
        if self.max_processes is not None and self.max_processes < 1:
            raise ValueError("Maximum Processes must be positive")
        if not 1 <= self.groups_per_slide <= 4:
            raise ValueError("Groups per slide must be 1-4")
        if self.processes_per_page is not None and self.processes_per_page < 1:
            raise ValueError("Processes per page must be positive")
        if self.start_process is not None and self.start_process < 1:
            raise ValueError("Start Process must be positive")
        if (
            self.end_process is not None
            and self.start_process is not None
            and self.end_process < self.start_process
        ):
            raise ValueError("End Process precedes start Process")
