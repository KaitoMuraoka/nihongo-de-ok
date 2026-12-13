#!/usr/bin/env python3
import json
import re
import sys

STRIP = re.compile(r"```.*?```|`[^`\n]*`|https?://\S+", re.S)
JA = re.compile(r"[぀-ヿ㐀-鿿]")
KANA = re.compile(r"[぀-ヿ]")
FOREIGN_WORD = re.compile(r"[^\W\d_぀-ヿ㐀-鿿]{2,}")  # 日本語以外の文字（Unicode letter）で 2 文字以上続く並び


def is_not_japanese(text):
    text = STRIP.sub(" ", text)
    foreign = len(FOREIGN_WORD.findall(text))
    ja = len(JA.findall(text))
    kana = len(KANA.findall(text))
    if foreign >= 10 and ja < foreign:   # 英語・ロシア語・アラビア語・韓国語など
        return True
    if ja >= 20 and kana < ja * 0.1:     # 漢字ばかりでかながない＝中国語
        return True
    return False


def last_text_from_transcript(path):
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.readlines()
    except OSError:
        return ""
    for line in reversed(lines):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if entry.get("type") != "assistant":
            continue
        content = entry.get("message", {}).get("content", [])
        texts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
        if texts:
            return "\n".join(texts)
    return ""


def main():
    data = json.load(sys.stdin)
    if data.get("stop_hook_active"):
        return
    text = data.get("last_assistant_message") or last_text_from_transcript(data.get("transcript_path", ""))
    if is_not_japanese(text):
        print(json.dumps({
            "decision": "block",
            "reason": "直前の応答が日本語ではありませんでした。同じ内容を日本語で書き直してください。",
        }, ensure_ascii=False))


def selftest():
    cases = [
        ("英語", "I have updated the file and the tests now pass successfully without any errors.", True),
        ("フランス語", "J'ai mis à jour le fichier et tous les tests passent maintenant sans aucune erreur.", True),
        ("ロシア語", "Я обновил файл, и теперь все тесты проходят успешно без каких-либо ошибок.", True),
        ("アラビア語", "لقد قمت بتحديث الملف والآن تنجح جميع الاختبارات بنجاح دون أي أخطاء على الإطلاق.", True),
        ("韓国語", "파일을 업데이트했으며 이제 모든 테스트가 오류 없이 성공적으로 통과합니다 정말로 확인했습니다.", True),
        ("中国語", "我已经更新了文件，现在所有测试都成功通过，没有任何错误。", True),
        ("日本語", "ファイルを更新し、テストがすべて通ることを確認しました。", False),
        ("識別子入りの日本語", "`UserDefaults` と `NotificationCenter` を使って settings を保存するように変更しました。", False),
        ("コードブロック付き", "```\nlet foo = bar.map { $0.value }.filter { $0 > 10 }.reduce(0, +) // many words here\n```\n修正しました。", False),
        ("短い英語", "OK, done.", False),
        ("漢字の多い日本語", "東京都千代田区丸の内一丁目の本社事務所移転計画概要を説明します。", False),
    ]
    for name, text, expected in cases:
        assert is_not_japanese(text) == expected, name
    print("ok")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
