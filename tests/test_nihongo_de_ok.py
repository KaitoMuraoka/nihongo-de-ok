import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hooks", "nihongo-de-ok.py")

# ファイル名にハイフンを含むので import 文では読み込めない
spec = importlib.util.spec_from_file_location("nihongo_de_ok", SCRIPT)
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)

ENGLISH = "I have updated the file and the tests now pass successfully without any errors."
JAPANESE = "ファイルを更新し、テストがすべて通ることを確認しました。"


def run_hook(payload):
    return subprocess.run(
        [sys.executable, SCRIPT],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )


def write_transcript(entries):
    f = tempfile.NamedTemporaryFile("w", suffix=".jsonl", encoding="utf-8", delete=False)
    with f:
        for entry in entries:
            f.write(entry if isinstance(entry, str) else json.dumps(entry, ensure_ascii=False))
            f.write("\n")
    return f.name


def assistant(*content):
    return {"type": "assistant", "message": {"content": list(content)}}


def text(s):
    return {"type": "text", "text": s}


class IsEnglishTest(unittest.TestCase):
    def test_english(self):
        self.assertTrue(hook.is_english(ENGLISH))

    def test_japanese(self):
        self.assertFalse(hook.is_english(JAPANESE))

    def test_japanese_with_identifiers(self):
        self.assertFalse(hook.is_english(
            "`UserDefaults` と `NotificationCenter` を使って settings を保存するように変更しました。"
        ))

    def test_code_block_is_ignored(self):
        self.assertFalse(hook.is_english(
            "```\nlet foo = bar.map { $0.value }.filter { $0 > 10 }.reduce(0, +) // many words here\n```\n修正しました。"
        ))

    def test_url_is_ignored(self):
        self.assertFalse(hook.is_english(
            "詳細は https://example.com/this/is/a/very/long/path/with/many/english/words/in/it を参照してください。"
        ))

    def test_short_reply(self):
        self.assertFalse(hook.is_english("OK, done."))

    def test_empty(self):
        self.assertFalse(hook.is_english(""))

    def test_word_threshold(self):
        self.assertFalse(hook.is_english(" ".join(["word"] * 9)))
        self.assertTrue(hook.is_english(" ".join(["word"] * 10)))

    def test_single_letters_are_not_words(self):
        self.assertFalse(hook.is_english(" ".join("abcdefghijklmnopqrst")))

    def test_japanese_count_equal_to_words_is_not_english(self):
        words = " ".join(["word"] * 10)
        self.assertFalse(hook.is_english(words + " " + "あ" * 10))
        self.assertTrue(hook.is_english(words + " " + "あ" * 9))


class LastTextFromTranscriptTest(unittest.TestCase):
    def transcript(self, entries):
        path = write_transcript(entries)
        self.addCleanup(os.remove, path)
        return path

    def test_missing_file(self):
        self.assertEqual(hook.last_text_from_transcript("/nonexistent/transcript.jsonl"), "")

    def test_empty_path(self):
        self.assertEqual(hook.last_text_from_transcript(""), "")

    def test_returns_last_assistant_text(self):
        path = self.transcript([
            assistant(text("first")),
            {"type": "user", "message": {"content": "question"}},
            assistant(text("second")),
        ])
        self.assertEqual(hook.last_text_from_transcript(path), "second")

    def test_skips_entries_after_last_assistant(self):
        path = self.transcript([
            assistant(text("answer")),
            {"type": "user", "message": {"content": "later"}},
            {"type": "system"},
        ])
        self.assertEqual(hook.last_text_from_transcript(path), "answer")

    def test_skips_assistant_without_text(self):
        path = self.transcript([
            assistant(text("answer")),
            assistant({"type": "tool_use", "name": "Bash", "input": {}}),
        ])
        self.assertEqual(hook.last_text_from_transcript(path), "answer")

    def test_joins_text_blocks(self):
        path = self.transcript([
            assistant(text("one"), {"type": "tool_use", "name": "Bash", "input": {}}, text("two")),
        ])
        self.assertEqual(hook.last_text_from_transcript(path), "one\ntwo")

    def test_skips_broken_lines(self):
        path = self.transcript([
            assistant(text("answer")),
            "{not json",
            "",
        ])
        self.assertEqual(hook.last_text_from_transcript(path), "answer")

    def test_no_assistant(self):
        path = self.transcript([{"type": "user", "message": {"content": "question"}}])
        self.assertEqual(hook.last_text_from_transcript(path), "")


class MainTest(unittest.TestCase):
    def assertBlocked(self, result):
        output = json.loads(result.stdout)
        self.assertEqual(output["decision"], "block")
        self.assertIn("日本語で書き直してください", output["reason"])

    def test_blocks_english(self):
        self.assertBlocked(run_hook({"last_assistant_message": ENGLISH}))

    def test_allows_japanese(self):
        self.assertEqual(run_hook({"last_assistant_message": JAPANESE}).stdout, "")

    def test_skips_when_stop_hook_active(self):
        result = run_hook({"last_assistant_message": ENGLISH, "stop_hook_active": True})
        self.assertEqual(result.stdout, "")

    def test_falls_back_to_transcript(self):
        path = write_transcript([assistant(text(ENGLISH))])
        self.addCleanup(os.remove, path)
        self.assertBlocked(run_hook({"transcript_path": path}))

    def test_message_takes_precedence_over_transcript(self):
        path = write_transcript([assistant(text(ENGLISH))])
        self.addCleanup(os.remove, path)
        result = run_hook({"last_assistant_message": JAPANESE, "transcript_path": path})
        self.assertEqual(result.stdout, "")

    def test_no_message_and_no_transcript(self):
        self.assertEqual(run_hook({}).stdout, "")


class SelftestTest(unittest.TestCase):
    def test_selftest_passes(self):
        result = subprocess.run(
            [sys.executable, SCRIPT, "--selftest"], capture_output=True, text=True, check=True
        )
        self.assertEqual(result.stdout.strip(), "ok")


if __name__ == "__main__":
    unittest.main()
