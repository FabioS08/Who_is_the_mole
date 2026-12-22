from pathlib import Path
import sys


def _bootstrap_paths() -> Path:

    '''
    It configures sys.path for both source execution and frozen PyInstaller bundles
    and returns the directory containing the frontend web assets.

    Outputs
    -------
     web_dir:Path
      The absolute path to the directory containing index.html, styles.css, and app.js
    '''

    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base_dir = Path(getattr(sys, "_MEIPASS"))

    else:
        base_dir = Path(__file__).resolve().parents[2]

    be_dir = base_dir / "src" / "BE"
    
    for candidate in (base_dir, be_dir):
    
        candidate_str = str(candidate)
    
        if candidate.exists() and candidate_str not in sys.path:
            sys.path.insert(0, candidate_str)

    return base_dir / "src" / "FE" / "web"


def launch_desktop_app(debug: bool = False) -> None:

    '''
    It creates and starts the native desktop application window powered by pywebview.

    Parameters
    ----------
     debug:bool
      Whether to enable web inspector developer tools (default: False)
    '''

    web_dir = _bootstrap_paths()
    index_file = web_dir / "index.html"

    if not index_file.exists():
        raise FileNotFoundError(f"Frontend entrypoint not found at {index_file}")

    import webview
    from src.FE.api import DesktopApi

    api = DesktopApi()

    window = webview.create_window(title = "Who is the Mole?", url = str(index_file), js_api = api, width = 1160, height = 780,
                                   min_size = (880, 620), background_color = "#0C0C0D")
    api.set_window(window)
    webview.start(http_server = True, debug = debug)


if __name__ == "__main__":
    launch_desktop_app(debug = "--debug" in sys.argv)