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


class IsNotJapaneseTest(unittest.TestCase):
    def test_english(self):
        self.assertTrue(hook.is_not_japanese(ENGLISH))

    def test_other_languages(self):
        cases = {
            "フランス語": "J'ai mis à jour le fichier et tous les tests passent maintenant sans aucune erreur.",
            "ロシア語": "Я обновил файл, и теперь все тесты проходят успешно без каких-либо ошибок.",
            "アラビア語": "لقد قمت بتحديث الملف والآن تنجح جميع الاختبارات بنجاح دون أي أخطاء على الإطلاق.",
            "韓国語": "파일을 업데이트했으며 이제 모든 테스트가 오류 없이 성공적으로 통과합니다 정말로 확인했습니다.",
            "中国語": "我已经更新了文件，现在所有测试都成功通过，没有任何错误。",
        }
        for name, text in cases.items():
            with self.subTest(name):
                self.assertTrue(hook.is_not_japanese(text))

    def test_japanese(self):
        self.assertFalse(hook.is_not_japanese(JAPANESE))

    def test_japanese_with_many_kanji(self):
        self.assertFalse(hook.is_not_japanese("東京都千代田区丸の内一丁目の本社事務所移転計画概要を説明します。"))

    def test_japanese_with_identifiers(self):
        self.assertFalse(hook.is_not_japanese(
            "`UserDefaults` と `NotificationCenter` を使って settings を保存するように変更しました。"
        ))

    def test_code_block_is_ignored(self):
        self.assertFalse(hook.is_not_japanese(
            "```\nlet foo = bar.map { $0.value }.filter { $0 > 10 }.reduce(0, +) // many words here\n```\n修正しました。"
        ))

    def test_url_is_ignored(self):
        self.assertFalse(hook.is_not_japanese(
            "詳細は https://example.com/this/is/a/very/long/path/with/many/english/words/in/it を参照してください。"
        ))

    def test_short_reply(self):
        self.assertFalse(hook.is_not_japanese("OK, done."))

    def test_empty(self):
        self.assertFalse(hook.is_not_japanese(""))

    def test_word_threshold(self):
        self.assertFalse(hook.is_not_japanese(" ".join(["word"] * 9)))
        self.assertTrue(hook.is_not_japanese(" ".join(["word"] * 10)))

    def test_single_letters_are_not_words(self):
        self.assertFalse(hook.is_not_japanese(" ".join("abcdefghijklmnopqrst")))

    def test_digits_are_not_words(self):
        self.assertFalse(hook.is_not_japanese(" ".join(["2026"] * 20)))

    def test_japanese_count_equal_to_words_is_not_foreign(self):
        words = " ".join(["word"] * 10)
        self.assertFalse(hook.is_not_japanese(words + " " + "あ" * 10))
        self.assertTrue(hook.is_not_japanese(words + " " + "あ" * 9))

    def test_chinese_kana_threshold(self):
        # 日本語の文字（漢字とかな）が 20 文字以上あり、かながその 1 割未満なら中国語とみなす
        self.assertTrue(hook.is_not_japanese("漢" * 20 + "の" * 2))   # かな 2 < 22 * 0.1
        self.assertFalse(hook.is_not_japanese("漢" * 20 + "の" * 3))  # かな 3 >= 23 * 0.1
        self.assertFalse(hook.is_not_japanese("漢" * 18 + "の" * 2))  # かな 2 == 20 * 0.1 はちょうど 1 割

    def test_chinese_length_threshold(self):
        self.assertFalse(hook.is_not_japanese("漢" * 19))
        self.assertTrue(hook.is_not_japanese("漢" * 20))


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
