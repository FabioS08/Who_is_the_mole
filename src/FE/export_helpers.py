from core.exporters import export_to_pdf, export_to_excel
from typing import Any, Dict, Tuple
from pathlib import Path


def get_export_settings(fmt: str, platform_name: str, safe_id: str) -> Tuple[str, str, Tuple[str, ...]]:

    '''
    It defines the file settings of a report according to the requested format.

    Parameters
    ----------
     fmt:str
      One of 'pdf' or 'excel'

     platform_name:str
      The analyzed social media platform

     safe_id:str
      The file-system-safe account identifier

    Outputs
    -------
     settings:Tuple[str, str, Tuple[str, ...]]
      The file extension, the suggested file name and the file types of the save dialog
    '''

    if fmt == "pdf":
        ext, file_types = ".pdf", ("PDF Document (*.pdf)",)

    else:
        ext, file_types = ".xlsx", ("Excel Workbook (*.xlsx)",)

    return ext, f"{platform_name}_{safe_id}_moles{ext}", file_types


def get_default_export_dir() -> str:

    '''
    It returns the folder where the save dialog opens: the Desktop if it exists,
    the home folder otherwise.

    Outputs
    -------
     directory:str
      The absolute path of the folder
    '''

    desktop = Path.home() / "Desktop"

    return str(desktop if desktop.exists() else Path.home())


def write_report(fmt: str, result: Dict[str, Any], final_path: str) -> None:

    '''
    It writes an analysis to a report file with the exporter of the requested format.

    Parameters
    ----------
     fmt:str
      One of 'pdf' or 'excel'

     result:Dict[str, Any]
      The stored analysis record, with its non-followers and statistics

     final_path:str
      The path of the file to create
    '''

    exporter = export_to_pdf if fmt == "pdf" else export_to_excel

    exporter(result["data"], final_path, stats = result["stats"])