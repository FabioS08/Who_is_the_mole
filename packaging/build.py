from pathlib import Path
import subprocess
import argparse
import platform
import shutil
import sys
import os


REPO_ROOT = Path(__file__).resolve().parents[1]
PACKAGING_DIR = REPO_ROOT / "packaging"
ASSETS_DIR = PACKAGING_DIR / "assets"
DIST_DIR = REPO_ROOT / "dist"
BUILD_DIR = REPO_ROOT / "build"
APP_DISPLAY_NAME = "Who is the Mole"
BUNDLE_IDENTIFIER = "com.fabios08.whoisthemole"


def ensure_icons() -> None:

    '''
    It ensures icon.ico and icon.icns exist before invoking PyInstaller.
    '''

    if (ASSETS_DIR / "icon.ico").exists() and (ASSETS_DIR / "icon.icns").exists():
        return

    sys.path.insert(0, str(PACKAGING_DIR))
    from generate_icon import generate_icons

    generate_icons(ASSETS_DIR)


def build_pyinstaller_args() -> list[str]:

    '''
    It constructs the cross-platform PyInstaller CLI arguments for macOS and Windows.
    '''

    entry_script = REPO_ROOT / "src" / "FE" / "app.py"
    web_assets = REPO_ROOT / "src" / "FE" / "web"
    be_path = REPO_ROOT / "src" / "BE"
    add_data_arg = f"{web_assets}{os.pathsep}src/FE/web"

    args = [
                str(entry_script),
                "--name", APP_DISPLAY_NAME,
                "--windowed",
                "--onedir",
                "--noconfirm",
                "--clean",
                "--distpath", str(DIST_DIR),
                "--workpath", str(BUILD_DIR),
                "--specpath", str(BUILD_DIR),
                "--paths", str(REPO_ROOT),
                "--paths", str(be_path),
                "--add-data", add_data_arg,
                "--collect-all", "webview",
                "--hidden-import", "src.FE.api",
                "--hidden-import", "core.platforms",
                "--hidden-import", "core.exporters",
                "--hidden-import", "core.exporters.styles.pdf",
                "--hidden-import", "core.exporters.styles.excel",
                "--hidden-import", "core.snapshots_manager",
                "--hidden-import", "core.utils",
            ]

    if sys.platform == "darwin":
        
        icon_file = ASSETS_DIR / "icon.icns"
        
        if icon_file.exists():
            args.extend(["--icon", str(icon_file)])
        
        args.extend(["--osx-bundle-identifier", BUNDLE_IDENTIFIER])

    elif sys.platform == "win32":
        
        icon_file = ASSETS_DIR / "icon.ico"
        
        if icon_file.exists():
            args.extend(["--icon", str(icon_file)])

    return args


def create_release_archive() -> Path:

    '''
    It creates a distributable ZIP archive of the built application bundle.
    On macOS, ditto is used so .app symlinks and bundle metadata stay intact.
    '''

    arch = platform.machine().lower()

    if sys.platform == "darwin":
        
        app_bundle = DIST_DIR / f"{APP_DISPLAY_NAME}.app"
        
        if not app_bundle.exists():
            raise FileNotFoundError(f"Expected macOS app bundle not found: {app_bundle}")

        archive_path = DIST_DIR / f"WhoIsTheMole-macOS-{arch}.zip"
        if archive_path.exists():
            archive_path.unlink()

        subprocess.run(
            ["ditto", "-c", "-k", "--sequesterRsrc", "--keepParent", str(app_bundle), str(archive_path)],
            check = True,
        )
        
        return archive_path

    if sys.platform == "win32":
        
        app_dir = DIST_DIR / APP_DISPLAY_NAME
        
        if not app_dir.exists():
            raise FileNotFoundError(f"Expected Windows build directory not found: {app_dir}")

        archive_base = DIST_DIR / f"WhoIsTheMole-Windows-{arch}"
        archive_file = Path(shutil.make_archive(str(archive_base), "zip", root_dir = DIST_DIR, base_dir = APP_DISPLAY_NAME))
        
        return archive_file

    app_dir = DIST_DIR / APP_DISPLAY_NAME
    archive_base = DIST_DIR / f"WhoIsTheMole-Linux-{arch}"
    
    return Path(shutil.make_archive(str(archive_base), "zip", root_dir = DIST_DIR, base_dir = APP_DISPLAY_NAME))


def main() -> int:

    parser = argparse.ArgumentParser(description = "Build standalone desktop bundles for Who is the Mole?")
    parser.add_argument("--archive", action = "store_true", help = "Also package the built app into a release ZIP")
    cli_args = parser.parse_args()

    ensure_icons()
    pyi_args = build_pyinstaller_args()

    print("Running PyInstaller with arguments:")
    print(" ", " ".join(pyi_args))

    import PyInstaller.__main__

    PyInstaller.__main__.run(pyi_args)

    if cli_args.archive:
        archive_path = create_release_archive()
        print(f"Created release archive: {archive_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())