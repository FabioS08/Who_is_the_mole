from typing import Any, Dict, List, Optional
from pathlib import Path
import platform


try:
    from src.FE import __version__ as APP_VERSION
except Exception:
    APP_VERSION = "1.0.0"


def build_app_info(snapshots_dir: Path, history_count: int) -> Dict[str, Any]:

    '''
    It builds the application information payload sent to the frontend.

    Parameters
    ----------
     snapshots_dir:Path
      The directory where the snapshot histories are stored

     history_count:int
      The number of saved snapshot histories

    Outputs
    -------
     app_info:Dict[str, Any]
      The application version, OS platform and snapshot storage details
    '''

    return {
                "ok": True,
                "version": APP_VERSION,
                "platform": platform.system(),
                "snapshots_dir": str(snapshots_dir),
                "history_count": history_count,
            }


def build_checkpoint_status(info: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:

    '''
    It builds the checkpoint status payload sent to the frontend.

    Parameters
    ----------
     info:Optional[Dict[str, Any]]
      The checkpoint details of a GitHub username, or None when no username was given

    Outputs
    -------
     checkpoint_status:Dict[str, Any]
      Whether a paused pagination checkpoint exists, with the details of its endpoints
    '''

    if info is None:
        return {"ok": True, "has_checkpoint": False, "endpoints": {}}

    return {"ok": True, **info}


def build_ui_row(index: int, item: Dict[str, Any], new_unfollowers: set) -> Dict[str, Any]:

    '''
    It builds the table row shown in the frontend for a single non-follower.

    Parameters
    ----------
     index:int
      The position of the row in the table, starting from 1

     item:Dict[str, Any]
      The non-follower record enriched with its unfollow date

     new_unfollowers:set
      The lowercase usernames of the newly detected unfollowers

    Outputs
    -------
     ui_row:Dict[str, Any]
      The position, username, profile URL, unfollow date and new unfollower flag
    '''

    username = str(item.get("username", ""))

    return {
                "index": index,
                "username": username,
                "url": str(item.get("url", "")),
                "unfollow_date": str(item.get("unfollow_date", "Unknown (Not in history)")),
                "is_new": username.lower() in new_unfollowers
            }


def build_result_record(platform_name: str, account_id: str, data: List[Dict[str, Any]], stats: Dict[str, Any]) -> Dict[str, Any]:

    '''
    It builds the record of an analysis that is kept in memory for later exports.

    Parameters
    ----------
     platform_name:str
      The analyzed social media platform

     account_id:str
      The analyzed account identifier

     data:List[Dict[str, Any]]
      The enriched list of non-followers

     stats:Dict[str, Any]
      The summary statistics of the analysis

    Outputs
    -------
     result_record:Dict[str, Any]
      The platform, account, non-followers and statistics of the analysis
    '''

    return {
                "platform": platform_name,
                "account_id": account_id,
                "data": data,
                "stats": stats
            }


def build_analysis_response(platform_name: str, account_id: str, stats: Dict[str, Any], ui_rows: List[Dict[str, Any]],
                             is_first_snapshot: bool) -> Dict[str, Any]:

    '''
    It builds the analysis payload sent to the frontend.

    Parameters
    ----------
     platform_name:str
      The analyzed social media platform

     account_id:str
      The analyzed account identifier

     stats:Dict[str, Any]
      The summary statistics of the analysis

     ui_rows:List[Dict[str, Any]]
      The table rows of the non-followers

     is_first_snapshot:bool
      Whether this is the first snapshot recorded for the account

    Outputs
    -------
     response:Dict[str, Any]
      The successful analysis result shown by the frontend
    '''

    return {
                "ok": True,
                "platform": platform_name,
                "account_id": account_id,
                "stats": stats,
                "non_followers": ui_rows,
                "is_first_snapshot": is_first_snapshot
            }


def build_github_error_response(error: str, checkpoint_info: Dict[str, Any]) -> Dict[str, Any]:

    '''
    It builds the payload sent to the frontend when a GitHub analysis fails.

    Parameters
    ----------
     error:str
      The message describing why the analysis failed

     checkpoint_info:Dict[str, Any]
      The checkpoint details of the analyzed GitHub username

    Outputs
    -------
     response:Dict[str, Any]
      The failed analysis result, stating whether the progress was saved in a checkpoint
    '''

    return {
                "ok": False,
                "error": error,
                "checkpoint_saved": checkpoint_info.get("has_checkpoint", False),
                "checkpoint_info": checkpoint_info
            }


def build_error_response(error: str) -> Dict[str, Any]:

    '''
    It builds the payload sent to the frontend when an operation cannot be completed.

    Parameters
    ----------
     error:str
      The message shown to the user

    Outputs
    -------
     response:Dict[str, Any]
      The failed result with its error message
    '''

    return {"ok": False, "error": error}


def build_success_response() -> Dict[str, Any]:

    '''
    It builds the payload sent to the frontend when an operation succeeds with no extra details.

    Outputs
    -------
     response:Dict[str, Any]
      The successful result
    '''

    return {"ok": True}


def build_cancelled_response() -> Dict[str, Any]:

    '''
    It builds the payload sent to the frontend when the user closes a native dialog without choosing.

    Outputs
    -------
     response:Dict[str, Any]
      The successful result, marked as cancelled
    '''

    return {"ok": True, "cancelled": True}


def build_selection_response(selected: Path, kind: str) -> Dict[str, Any]:

    '''
    It builds the payload sent to the frontend when the user picks an Instagram export.

    Parameters
    ----------
     selected:Path
      The chosen file or folder

     kind:str
      One of 'zip' or 'folder'

    Outputs
    -------
     response:Dict[str, Any]
      The path, name and kind of the selection
    '''

    return {
                "ok": True,
                "cancelled": False,
                "path": str(selected),
                "name": selected.name,
                "kind": kind
            }


def build_export_response(final_path: str) -> Dict[str, Any]:

    '''
    It builds the payload sent to the frontend when a report has been exported.

    Parameters
    ----------
     final_path:str
      The path of the saved report

    Outputs
    -------
     response:Dict[str, Any]
      The path and file name of the report
    '''

    return {
                "ok": True,
                "cancelled": False,
                "path": final_path,
                "name": Path(final_path).name
            }