from unittest.mock import MagicMock, patch
from pathlib import Path
import tempfile
import unittest
import zipfile
import json
import sys


REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "src" / "BE") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "src" / "BE"))

from core.platforms.instagram_export_checker import InstagramExportChecker
from core.platforms.github_api_checker import GithubApiChecker
from core import utils as core_utils
from src.FE.api import DesktopApi


def _make_instagram_zip(zip_path: Path, followers: list[str], following: list[str]) -> None:
    followers_payload = [
        {"string_list_data": [{"value": u, "href": f"https://www.instagram.com/{u}", "timestamp": 1700000000}]}
        for u in followers
    ]
    following_payload = {
        "relationships_following": [
            {"title": u, "string_list_data": [{"href": f"https://www.instagram.com/{u}", "timestamp": 1700000000}]}
            for u in following
        ]
    }

    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr(
            "connections/followers_and_following/followers_1.json",
            json.dumps(followers_payload),
        )
        zf.writestr(
            "connections/followers_and_following/following.json",
            json.dumps(following_payload),
        )
        # Ensure macOS metadata junk is ignored
        zf.writestr("__MACOSX/connections/followers_and_following/._followers_1.json", "corrupt")


class TestFrozenPathUtils(unittest.TestCase):

    def test_source_mode_uses_project_root(self):
        self.assertFalse(core_utils.is_frozen())
        self.assertEqual(core_utils.get_bundle_dir(), core_utils.get_project_root())
        self.assertEqual(core_utils.get_data_dir(), core_utils.get_project_root())

    def test_frozen_mode_resolves_os_data_dir(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            with patch.object(sys, "frozen", True, create = True), \
                 patch.object(sys, "_MEIPASS", tmpdir, create = True):
                self.assertTrue(core_utils.is_frozen())
                self.assertEqual(core_utils.get_bundle_dir(), Path(tmpdir))

                with patch.object(sys, "platform", "darwin"):
                    self.assertTrue(str(core_utils.get_data_dir()).endswith("Library/Application Support/WhoIsTheMole"))

                with patch.object(sys, "platform", "win32"), \
                     patch.dict("os.environ", {"APPDATA": "/fake/roaming"}, clear = False):
                    self.assertEqual(core_utils.get_data_dir(), Path("/fake/roaming") / "WhoIsTheMole")


class TestInstagramZipSupport(unittest.TestCase):

    def test_parses_instagram_zip_directly(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            zip_path = Path(tmpdir) / "instagram-export.zip"
            _make_instagram_zip(
                zip_path,
                followers = ["alice", "bob"],
                following = ["alice", "charlie", "dana"],
            )

            checker = InstagramExportChecker(zip_path)
            followers = checker.get_followers()
            following = checker.get_following()
            non_followers = checker.get_non_followers()

            self.assertEqual([u["username"] for u in followers], ["alice", "bob"])
            self.assertEqual([u["username"] for u in following], ["alice", "charlie", "dana"])
            self.assertEqual([u["username"] for u in non_followers], ["charlie", "dana"])

    def test_corrupt_zip_raises_runtime_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            bad_zip = Path(tmpdir) / "broken.zip"
            bad_zip.write_text("not a real zip archive", encoding = "utf-8")

            checker = InstagramExportChecker(bad_zip)
            with self.assertRaises(RuntimeError):
                checker.get_followers()


class TestGithubProgressAndCheckpoint(unittest.TestCase):

    def test_progress_callback_and_checkpoint_info(self):
        messages: list[str] = []
        with tempfile.TemporaryDirectory() as tmpdir:
            checker = GithubApiChecker(
                "octocat",
                checkpoint_dir = tmpdir,
                progress_callback = messages.append,
            )

            page1 = MagicMock(status_code = 200)
            page1.json.return_value = [{"login": "alice", "html_url": "https://github.com/alice"}]
            page2 = MagicMock(status_code = 200)
            page2.json.return_value = []

            with patch("core.platforms.github_api_checker.requests.get", side_effect = [page1, page2]):
                followers = checker.get_followers()

            self.assertEqual(len(followers), 1)
            self.assertTrue(any("Fetching GitHub followers" in m for m in messages))
            self.assertFalse(checker.get_checkpoint_info()["has_checkpoint"])


class TestDesktopApi(unittest.TestCase):

    def test_instagram_two_runs_detects_new_unfollower_and_exports(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            zip_day1 = tmp / "day1.zip"
            zip_day2 = tmp / "day2.zip"
            _make_instagram_zip(zip_day1, followers = ["alice", "bob"], following = ["alice", "bob", "charlie"])
            _make_instagram_zip(zip_day2, followers = ["alice"], following = ["alice", "bob", "charlie"])

            with patch("core.utils.get_data_dir", return_value = tmp):
                api = DesktopApi()

                # Run 1: baseline snapshot
                res1 = api.analyze_instagram(str(zip_day1), account_label = "my_ig")
                self.assertTrue(res1["ok"])
                self.assertTrue(res1["is_first_snapshot"])
                self.assertEqual(res1["stats"]["non_followers"], 1)
                self.assertEqual(res1["stats"]["new_unfollowers"], 0)

                # Run 2: bob unfollowed
                res2 = api.analyze_instagram(str(zip_day2), account_label = "my_ig")
                self.assertTrue(res2["ok"])
                self.assertFalse(res2["is_first_snapshot"])
                self.assertEqual(res2["stats"]["non_followers"], 2)
                self.assertEqual(res2["stats"]["new_unfollowers"], 1)

                rows_by_user = {r["username"]: r for r in res2["non_followers"]}
                self.assertTrue(rows_by_user["bob"]["is_new"])
                self.assertFalse(rows_by_user["charlie"]["is_new"])

                # Mock pywebview window Save Dialog for PDF & Excel exports
                fake_window = MagicMock()
                api.set_window(fake_window)

                fake_webview = MagicMock()
                fake_webview.FileDialog.SAVE = 30

                pdf_target = tmp / "out_report"
                excel_target = tmp / "out_sheet"

                with patch.dict(sys.modules, {"webview": fake_webview}):
                    fake_window.create_file_dialog.return_value = str(pdf_target)
                    pdf_res = api.export_report("pdf")
                    self.assertTrue(pdf_res["ok"])
                    self.assertFalse(pdf_res["cancelled"])
                    self.assertTrue(Path(pdf_res["path"]).exists())

                    fake_window.create_file_dialog.return_value = str(excel_target)
                    xlsx_res = api.export_report("excel")
                    self.assertTrue(xlsx_res["ok"])
                    self.assertFalse(xlsx_res["cancelled"])
                    self.assertTrue(Path(xlsx_res["path"]).exists())

    def test_instagram_html_only_zip_returns_helpful_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            html_zip = Path(tmpdir) / "html_export.zip"
            with zipfile.ZipFile(html_zip, "w") as zf:
                zf.writestr("followers_and_following/followers_1.html", "<html></html>")

            api = DesktopApi()
            res = api.analyze_instagram(str(html_zip))
            self.assertFalse(res["ok"])
            self.assertIn("JSON format", res["error"])

    def test_open_external_url_blocks_unsafe_schemes(self):
        api = DesktopApi()
        self.assertFalse(api.open_external_url("javascript:alert(1)")["ok"])
        self.assertFalse(api.open_external_url("file:///etc/passwd")["ok"])

        with patch("src.FE.api.webbrowser.open") as mock_open:
            res = api.open_external_url("https://github.com/octocat")
            self.assertTrue(res["ok"])
            mock_open.assert_called_once_with("https://github.com/octocat")

    def test_frontend_assets_and_packaging_script(self):
        web_dir = REPO_ROOT / "src" / "FE" / "web"
        self.assertTrue((web_dir / "index.html").exists())
        index_html = (web_dir / "index.html").read_text(encoding="utf-8")
        for name in ("base.css", "chrome.css", "controls.css", "results.css"):
            self.assertTrue((web_dir / "css" / name).exists())
            self.assertIn(f'href="css/{name}"', index_html)
        self.assertTrue((web_dir / "app.js").exists())

        sys.path.insert(0, str(REPO_ROOT / "packaging"))
        import build as pkg_build

        args = pkg_build.build_pyinstaller_args()
        self.assertIn("--windowed", args)
        self.assertIn("--onedir", args)
        self.assertIn("webview", args)
        self.assertTrue(any("src/FE/web" in arg for arg in args))


if __name__ == "__main__":
    unittest.main()
