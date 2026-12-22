from typing import Any, Dict, List, Optional
from pathlib import Path
import webbrowser
import subprocess
import json
import sys
import re
import os


def _ensure_backend_on_path() -> None:

    '''
    It ensures the backend package directory is available on sys.path both when
    running from source and when running inside a frozen PyInstaller bundle.
    '''

    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        be_dir = Path(getattr(sys, "_MEIPASS")) / "src" / "BE"

    else:
        be_dir = Path(__file__).resolve().parents[1] / "BE"

    be_str = str(be_dir)
    
    if be_dir.exists() and be_str not in sys.path:
        sys.path.insert(0, be_str)


_ensure_backend_on_path()


from src.FE.responses import build_app_info, build_checkpoint_status, build_ui_row, build_result_record, build_analysis_response,   \
                             build_github_error_response, build_error_response, build_success_response, build_cancelled_response,   \
                             build_selection_response, build_export_response
from src.FE.export_helpers import get_export_settings, get_default_export_dir, write_report
from core.utils import create_stats, ensure_file_extension, is_web_url, resolve_project_path
from core.platforms import GithubApiChecker, InstagramExportChecker
from core.snapshots_manager import SnapshotManager


def _sanitize_account_id(raw_label: str, fallback: str = "local_export") -> str:

    '''
    It sanitizes a user-provided account label so it is safe to use inside
    snapshot and report file names.

    Parameters
    ----------
     raw_label:str
      Raw label string entered by the user

     fallback:str
      Default identifier used when the sanitized result is empty

    Outputs
    -------
     safe_id:str
      File-system-safe account identifier
    '''

    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", (raw_label or "").strip()).strip("._-")
    return cleaned or fallback


def _get_webview_dialog_type(webview_module: Any, kind: str) -> Any:

    '''
    It resolves the appropriate pywebview dialog constant across pywebview 4.x and 5.x+.

    Parameters
    ----------
     webview_module:Any
      Imported pywebview module

     kind:str
      One of 'OPEN', 'FOLDER', or 'SAVE'

    Outputs
    -------
     dialog_type:Any
      The dialog type enum/constant supported by the installed pywebview version
    '''

    file_dialog_enum = getattr(webview_module, "FileDialog", None)

    if file_dialog_enum is not None and hasattr(file_dialog_enum, kind):
        return getattr(file_dialog_enum, kind)

    legacy_map = {
                    "OPEN": "OPEN_DIALOG",
                    "FOLDER": "FOLDER_DIALOG",
                    "SAVE": "SAVE_DIALOG",
                }
    
    return getattr(webview_module, legacy_map[kind])


def _open_in_os(target: Path) -> None:

    '''
    It opens a local file or directory using the operating system default handler.

    Parameters
    ----------
     target:Path
      Existing local file or directory path
    '''

    if sys.platform == "darwin":
        subprocess.Popen(["open", str(target)])

    elif sys.platform == "win32":
        os.startfile(str(target))  # type: ignore[attr-defined]
    
    else:
        subprocess.Popen(["xdg-open", str(target)])


def _get_selected_path(dialog_result: Any) -> str:

    '''
    It extracts the chosen path from a native dialog result, which pywebview returns
    either as a string or as a sequence of strings.

    Parameters
    ----------
     dialog_result:Any
      The non-empty value returned by the dialog

    Outputs
    -------
     selected_path:str
      The first chosen path
    '''

    return dialog_result[0] if isinstance(dialog_result, (list, tuple)) else str(dialog_result)


class DesktopApi:

    '''
    It exposes backend operations to the pywebview HTML/CSS/JS frontend via
    the window.pywebview.api bridge.
    '''

    def __init__(self) -> None:

        self._window: Any = None
        self._last_result: Optional[Dict[str, Any]] = None
        self._results_by_platform: Dict[str, Dict[str, Any]] = {}


    def set_window(self, window: Any) -> None:

        '''
        It attaches the active pywebview window instance used for native file
        dialogs and live progress callbacks.
        '''

        self._window = window


    def _emit_progress(self, message: str) -> None:

        '''
        It sends a live progress status message to the frontend window if attached.
        '''

        if self._window is None:
            return

        try:

            payload = json.dumps(str(message))
            self._window.evaluate_js(f"window.onAnalysisProgress && window.onAnalysisProgress({payload})")

        except Exception:
            pass


    def get_app_info(self) -> Dict[str, Any]:

        '''
        It returns application metadata, OS platform details, and the local
        snapshot storage path.
        '''

        snapshots_dir = resolve_project_path("snapshots")
        snapshots_dir.mkdir(parents = True, exist_ok = True)

        history_files = sorted(
                                f.name for f in snapshots_dir.glob("*_history.json")
                                if not f.name.endswith(".example.json")
                            )

        app_info = build_app_info(snapshots_dir, len(history_files))

        return app_info


    def check_github_checkpoint(self, username: str) -> Dict[str, Any]:

        '''
        It checks whether a paused pagination checkpoint exists for a GitHub username.
        '''

        cleaned = (username or "").strip().lstrip("@")
        info = None

        if cleaned:
            checker = GithubApiChecker(cleaned)
            info = checker.get_checkpoint_info()

        checkpoint_status = build_checkpoint_status(info)

        return checkpoint_status


    def _run_snapshot_and_build_response(self, platform_name: str, account_id: str, followers: List[Dict[str, Any]], following: List[Dict[str, Any]],
                                         non_followers: List[Dict[str, Any]]) -> Dict[str, Any]:

        '''
        It processes historical snapshots, marks newly detected unfollowers,
        caches the latest run for exports, and returns the frontend payload.
        '''

        snapshot_manager = SnapshotManager(platform_name, account_id)
        enriched = snapshot_manager.process(followers, non_followers)
        stats = create_stats(following, followers, enriched, snapshot_manager)
        ui_rows: List[Dict[str, Any]] = []

        for idx, item in enumerate(enriched, start = 1):
            ui_rows.append(build_ui_row(idx, item, snapshot_manager.new_unfollowers))

        result_record = build_result_record(platform_name, account_id, enriched, stats)
        self._last_result = result_record
        self._results_by_platform[platform_name] = result_record
        response = build_analysis_response(platform_name, account_id, stats, ui_rows, snapshot_manager.is_first_snapshot)

        return response


    def analyze_github(self, username: str, token: str = "") -> Dict[str, Any]:

        '''
        It audits a GitHub profile and compares it against the local snapshot ledger.
        '''

        cleaned_user = (username or "").strip().lstrip("@")
        cleaned_token = (token or "").strip() or None

        if not cleaned_user:
            response = build_error_response("Please enter a GitHub username.")
            return response

        try:

            self._emit_progress(f"Connecting to GitHub for @{cleaned_user}...")
            checker = GithubApiChecker(username = cleaned_user, token = cleaned_token, progress_callback = self._emit_progress)

            followers = checker.get_followers()
            following = checker.get_following()
            non_followers = checker.get_non_followers()

            self._emit_progress("Updating local historical snapshot...")
            return self._run_snapshot_and_build_response(platform_name = "github", account_id = cleaned_user, followers = followers,
                                                         following = following, non_followers = non_followers)

        except Exception as exc:
            checkpoint_info = GithubApiChecker(cleaned_user).get_checkpoint_info()
            response = build_github_error_response(str(exc), checkpoint_info)

            return response


    def pick_instagram_zip(self) -> Dict[str, Any]:

        '''
        It opens a native OS file picker to select a Meta Instagram .zip archive.
        '''

        if self._window is None:
            response = build_error_response("Desktop window is not ready.")

            return response

        try:
            import webview

            dialog_type = _get_webview_dialog_type(webview, "OPEN")
            result = self._window.create_file_dialog(
                dialog_type,
                allow_multiple = False,
                file_types = ("ZIP Archives (*.zip)", "All files (*.*)"),
            )

            if not result:
                response = build_cancelled_response()

                return response

            selected = Path(_get_selected_path(result))
            response = build_selection_response(selected, "zip")

            return response

        except Exception as exc:
            response = build_error_response(f"Could not open file picker: {exc}")

            return response


    def pick_instagram_folder(self) -> Dict[str, Any]:

        '''
        It opens a native OS folder picker to select an extracted Instagram export directory.
        '''

        if self._window is None:
            response = build_error_response("Desktop window is not ready.")
            return response

        try:

            import webview

            dialog_type = _get_webview_dialog_type(webview, "FOLDER")
            result = self._window.create_file_dialog(dialog_type)

            if not result:
                response = build_cancelled_response()
                return response

            selected = Path(_get_selected_path(result))
            response = build_selection_response(selected, "folder")

            return response

        except Exception as exc:
            response = build_error_response(f"Could not open folder picker: {exc}")
            return response


    def analyze_instagram(self, export_path: str, account_label: str = "local_export") -> Dict[str, Any]:

        '''
        It audits a local Instagram JSON export (.zip archive or extracted folder).
        '''

        raw_path = (export_path or "").strip()
        if not raw_path:
            response = build_error_response("Please select an Instagram .zip archive or extracted export folder.")
            return response

        target = Path(raw_path)
        if not target.exists():
            response = build_error_response(f"Selected path does not exist: {target}")
            return response

        account_id = _sanitize_account_id(account_label, fallback = "local_export")

        try:

            self._emit_progress("Reading Instagram export files...")
            checker = InstagramExportChecker(target)

            followers = checker.get_followers()
            following = checker.get_following()

            if not followers and not following:
                response = build_error_response(
                                            "No Instagram followers or following JSON files were found in the selected export. "
                                                  "Make sure you requested your Meta export in JSON format (not HTML)."
                                                )
                return response

            self._emit_progress("Comparing followers and updating local snapshot...")
            non_followers = checker.get_non_followers()

            return self._run_snapshot_and_build_response(platform_name = "instagram", account_id = account_id, followers = followers,
                                                         following = following, non_followers = non_followers)

        except Exception as exc:
            response = build_error_response(str(exc))
            return response


    def export_report(self, fmt: str, platform_name: Optional[str] = None) -> Dict[str, Any]:

        '''
        It opens a native Save File dialog and exports the most recent analysis
        (for the requested platform, or the latest run overall) to either a styled
        PDF document or an Excel (.xlsx) workbook.
        '''

        result = (self._results_by_platform.get(platform_name) if platform_name else self._last_result)

        if result is None:
            response = build_error_response("Run an analysis first before exporting a report.")
            return response

        if self._window is None:
            response = build_error_response("Desktop window is not ready.")
            return response

        fmt_lower = (fmt or "").strip().lower()
        if fmt_lower not in ("pdf", "excel"):
            response = build_error_response(f"Unsupported export format: {fmt}")
            return response

        safe_id = _sanitize_account_id(result["account_id"], fallback = "report")
        ext, default_filename, file_types = get_export_settings(fmt_lower, result["platform"], safe_id)

        try:
            import webview

            dialog_type = _get_webview_dialog_type(webview, "SAVE")
            save_result = self._window.create_file_dialog(dialog_type, directory = get_default_export_dir(), save_filename = default_filename,
                                                          file_types = file_types)

            if not save_result:
                response = build_cancelled_response()
                return response

            final_path = ensure_file_extension(_get_selected_path(save_result), ext)
            write_report(fmt_lower, result, final_path)

            response = build_export_response(final_path)
            return response

        except Exception as exc:
            response = build_error_response(f"Export failed: {exc}")
            return response


    def open_external_url(self, url: str) -> Dict[str, Any]:

        '''
        It opens an http/https URL in the user's default web browser.
        '''

        if not is_web_url(url):
            response = build_error_response("Only http:// and https:// links can be opened.")
            return response

        try:

            webbrowser.open(url)
            response = build_success_response()
            return response
        
        except Exception as exc:
            response = build_error_response(str(exc))
            return response


    def open_local_path(self, path: str) -> Dict[str, Any]:

        '''
        It opens an existing local file or folder in Finder / File Explorer.
        '''

        target = Path(path)

        if not target.exists():
            response = build_error_response("File or folder not found.")
            return response

        try:

            _open_in_os(target)
            response = build_success_response()
            return response
        
        except Exception as exc:
            response = build_error_response(str(exc))
            return response


    def open_snapshots_folder(self) -> Dict[str, Any]:

        '''
        It opens the local snapshots directory where historical follower ledgers are stored.
        '''

        snapshots_dir = resolve_project_path("snapshots")
        snapshots_dir.mkdir(parents = True, exist_ok = True)
    
        return self.open_local_path(str(snapshots_dir))