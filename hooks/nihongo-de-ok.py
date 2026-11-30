#!/usr/bin/env python3
import json
import re
import sys

STRIP = re.compile(r"```.*?```|`[^`\n]*`|https?://\S+", re.S)
JA = re.compile(r"[぀-ヿ㐀-鿿]")
EN_WORD = re.compile(r"[A-Za-z]{2,}")


def is_english(text):
    text = STRIP.sub(" ", text)
    words = len(EN_WORD.findall(text))
    return words >= 10 and len(JA.findall(text)) < words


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
    if is_english(text):
        print(json.dumps({
            "decision": "block",
            "reason": "直前の応答が英語でした。同じ内容を日本語で書き直してください。",
        }, ensure_ascii=False))


def selftest():
    assert is_english("I have updated the file and the tests now pass successfully without any errors.")
    assert not is_english("ファイルを更新し、テストがすべて通ることを確認しました。")
    assert not is_english("`UserDefaults` と `NotificationCenter` を使って settings を保存するように変更しました。")
    assert not is_english("```\nlet foo = bar.map { $0.value }.filter { $0 > 10 }.reduce(0, +) // many words here\n```\n修正しました。")
    assert not is_english("OK, done.")
    print("ok")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else main()
