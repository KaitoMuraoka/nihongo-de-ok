# nihongo-de-ok（日本語でおk）

[English](#english)

Claude Code が英語で応答したら、同じ内容を日本語で書き直させる Claude Code プラグインです。
CLAUDE.md で日本語での応答を指示していても英語の応答が返ってくることがあるので、応答の終了時に判定して書き直させます。

## 導入

Claude Code で次のコマンドを実行します。

```
/plugin marketplace add <このリポジトリのパスまたは URL>
/plugin install nihongo-de-ok@nihongo-de-ok
```

python3 が必要です。
標準ライブラリだけを使うので、追加のパッケージは要りません。

## 仕組み

Stop フックで最後の応答を判定し、英語なら終了をブロックして「同じ内容を日本語で書き直してください」と指示します。
書き直した応答は判定しないので、ブロックが繰り返されることはありません。

判定ではまずコードブロック、インラインコード、URL を取り除きます。
そのうえで英単語（2 文字以上のアルファベット）が 10 語以上あり、日本語の文字数（ひらがな、カタカナ、漢字）がそれより少なければ英語とみなします。
日本語の文は 1 単語あたりの文字数が多いので、識別子が多く混ざる応答でも日本語の文字数が英単語数を上回ります。

## 制限事項

英語での応答を自分で頼んだときもブロックされます。
サブエージェントの応答は判定しません。

## 動作確認

英語判定だけを手早く確かめるときは、セルフテストを実行します。

```
python3 hooks/nihongo-de-ok.py --selftest
```

フックの入出力と transcript の読み込みまで含めたテストは、次のコマンドで実行します。

```
python3 -m unittest discover -s tests -v
```

main ブランチへの push と pull request のたびに、GitHub Actions が同じテストを実行します。

---

## English

nihongo-de-ok is a Claude Code plugin that makes Claude rewrite its reply in Japanese whenever it answers in English.

The name comes from "日本語でおk" (*nihongo de OK*), a Japanese internet slang phrase meaning "Japanese, please." It is a playful reply to someone who suddenly switches to a language you didn't ask for.
This plugin is meant for people who use Claude Code in Japanese and keep getting English replies even though their CLAUDE.md asks for Japanese.

### Installation

Run these commands in Claude Code:

```
/plugin marketplace add <path or URL of this repository>
/plugin install nihongo-de-ok@nihongo-de-ok
```

Requires python3. Only the standard library is used, so there is nothing else to install.

### How it works

A Stop hook inspects Claude's last reply.
If the reply is in English, the hook blocks the stop and tells Claude to rewrite the same content in Japanese.
The rewritten reply is not checked again, so the hook never loops.

To decide whether a reply is English, the hook first removes code blocks, inline code, and URLs.
It then counts English words (runs of two or more ASCII letters) and Japanese characters (hiragana, katakana, and kanji).
A reply is treated as English when it has at least 10 English words and fewer Japanese characters than English words.
Japanese sentences use several characters per word, so a Japanese reply that mentions many identifiers still has more Japanese characters than English words.

### Limitations

- Replies are blocked even when you explicitly ask Claude to answer in English.
- Subagent replies are not checked.

### Testing

For a quick check of the English detection only, run the self-test:

```
python3 hooks/nihongo-de-ok.py --selftest
```

To also test the hook's input and output and the transcript parsing, run:

```
python3 -m unittest discover -s tests -v
```

GitHub Actions runs the same tests on every push to main and on every pull request.
