from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALLER_PATH = ROOT / "scripts" / "install_agent_notifier.py"
NOTIFIER_PATH = ROOT / ".codex" / "notifications" / "notify-turn-complete.ps1"


def load_installer():
    spec = importlib.util.spec_from_file_location("install_agent_notifier", INSTALLER_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class AgentNotifierConfigTests(unittest.TestCase):
    def setUp(self):
        self.installer = load_installer()

    def test_update_config_inserts_top_level_notify_before_first_table(self):
        command = [
            "powershell.exe",
            "-File",
            r"C:\Users\test\.codex\notifications\notify-turn-complete.ps1",
        ]
        original = 'model = "test"\n\n[model_providers.magpie]\nname = "test"\n'

        updated = self.installer.update_config_text(original, command)

        self.assertIn(self.installer.render_notify_assignment(command), updated)
        self.assertLess(updated.index("notify = ["), updated.index("[model_providers.magpie]"))
        try:
            import tomllib
        except ImportError:
            return
        self.assertEqual(tomllib.loads(updated)["notify"], command)

    def test_update_config_replaces_existing_multiline_notify(self):
        command = ["powershell.exe", "-File", r"C:\new\notify.ps1"]
        original = (
            'model = "test"\n'
            "notify = [\n"
            '  "old.exe",\n'
            '  "--flag",\n'
            "]\n\n"
            "[model_providers.magpie]\n"
            'name = "test"\n'
        )

        updated = self.installer.update_config_text(original, command)
        updated_again = self.installer.update_config_text(updated, command)

        self.assertEqual(updated, updated_again)
        self.assertEqual(updated.count("notify = ["), 1)
        self.assertNotIn("old.exe", updated)
        self.assertIn(self.installer.render_notify_assignment(command), updated)


@unittest.skipUnless(
    shutil.which("powershell.exe") and NOTIFIER_PATH.is_file(),
    "Windows PowerShell is required for notifier integration tests",
)
class AgentNotifierPowerShellTests(unittest.TestCase):
    def run_notifier_process(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(NOTIFIER_PATH),
                "-DryRun",
                *arguments,
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
            check=False,
        )

    def run_notifier(self, payload: dict[str, object]) -> dict[str, object]:
        result = self.run_notifier_process(
            "-PayloadJson",
            json.dumps(payload, ensure_ascii=False),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def run_notifier_args(self, *arguments: str) -> dict[str, object]:
        result = self.run_notifier_process(*arguments)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_dry_run_builds_project_title_and_summary(self):
        payload = {
            "type": "agent-turn-complete",
            "cwd": r"E:\longhu_rader",
            "last-assistant-message": "已完成后台通知，并验证脚本可以正常执行。",
        }

        notification = self.run_notifier(payload)

        self.assertEqual(notification["title"], "Codex 任务完成 - longhu_rader")
        self.assertEqual(
            notification["body"],
            "已完成后台通知，并验证脚本可以正常执行。",
        )
        self.assertTrue(notification["appId"])
        self.assertIsNone(notification["launchUri"])

    def test_dry_run_builds_conversation_launch_uri(self):
        payload = {
            "type": "agent-turn-complete",
            "thread-id": "B5F6C1C2-1111-2222-3333-444455556666",
            "cwd": r"E:\longhu_rader",
            "last-assistant-message": "任务完成。",
        }

        notification = self.run_notifier(payload)

        self.assertEqual(
            notification["launchUri"],
            "vscode://openai.chatgpt/local/b5f6c1c2-1111-2222-3333-444455556666",
        )

    def test_dry_run_ignores_invalid_thread_id(self):
        payload = {
            "type": "agent-turn-complete",
            "thread-id": "../../outside",
            "cwd": r"E:\longhu_rader",
            "last-assistant-message": "任务完成。",
        }

        notification = self.run_notifier(payload)

        self.assertIsNone(notification["launchUri"])

    def test_dry_run_uses_generic_body_when_summary_is_missing(self):
        payload = {
            "type": "agent-turn-complete",
            "cwd": r"E:\longhu_rader",
            "last-assistant-message": None,
        }

        notification = self.run_notifier(payload)

        self.assertEqual(notification["body"], "本轮任务已处理完成。")

    def test_dry_run_accepts_event_name_followed_by_json(self):
        payload = {
            "type": "agent-turn-complete",
            "cwd": r"E:\longhu_rader",
            "last-assistant-message": "新版通知参数格式验证通过。",
        }

        notification = self.run_notifier_args(
            "agent-turn-complete",
            json.dumps(payload, ensure_ascii=False),
        )

        self.assertEqual(notification["title"], "Codex 任务完成 - longhu_rader")
        self.assertEqual(notification["body"], "新版通知参数格式验证通过。")

    def test_dry_run_accepts_json_as_positional_argument(self):
        payload = {
            "type": "agent-turn-complete",
            "cwd": r"E:\longhu_rader",
            "last-assistant-message": "位置参数 JSON 验证通过。",
        }

        notification = self.run_notifier_args(
            json.dumps(payload, ensure_ascii=False),
        )

        self.assertEqual(notification["body"], "位置参数 JSON 验证通过。")

    def test_dry_run_accepts_event_name_without_json(self):
        notification = self.run_notifier_args("agent-turn-complete")

        self.assertEqual(notification["body"], "本轮任务已处理完成。")

    def test_dry_run_ignores_other_notification_events(self):
        payload = {"type": "approval-requested"}

        result = self.run_notifier_process(
            "approval-requested",
            json.dumps(payload, ensure_ascii=False),
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
