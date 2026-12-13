# nihongo-de-ok（日本語でおk）

[English](#english)

Claude Code が日本語以外で応答したら、同じ内容を日本語で書き直させる Claude Code プラグインです。
CLAUDE.md で日本語での応答を指示していても英語などの応答が返ってくることがあるので、応答の終了時に判定して書き直させます。

## 導入

Claude Code で次のコマンドを実行します。

```
/plugin marketplace add KaitoMuraoka/nihongo-de-ok
/plugin install nihongo-de-ok@nihongo-de-ok
```

python3 が必要です。
標準ライブラリだけを使うので、追加のパッケージは要りません。

## 仕組み

Stop フックで最後の応答を判定し、日本語でなければ終了をブロックして「同じ内容を日本語で書き直してください」と指示します。
書き直した応答は判定しないので、ブロックが繰り返されることはありません。

判定ではまずコードブロック、インラインコード、URL を取り除きます。
そのうえで日本語以外の文字の単語（英字、キリル文字、ハングルなど、日本語以外の文字が 2 文字以上続く並び）が 10 語以上あり、日本語の文字数（ひらがな、カタカナ、漢字）がそれより少なければ日本語ではないとみなします。
日本語の文は 1 単語あたりの文字数が多いので、識別子が多く混ざる応答でも日本語の文字数が単語数を上回ります。
また、日本語の文字が 20 文字以上あり、そのうちかなが 1 割に満たなければ中国語とみなします。

## 制限事項

英語など日本語以外での応答を自分で頼んだときもブロックされます。
地名や用語の一覧のように、漢字ばかりでかながほとんどない日本語の応答は、中国語と誤判定されることがあります。
サブエージェントの応答は判定しません。

## 動作確認

言語の判定だけを手早く確かめるときは、セルフテストを実行します。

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

nihongo-de-ok is a Claude Code plugin that makes Claude rewrite its reply in Japanese whenever it answers in a language other than Japanese.

The name comes from "日本語でおk" (*nihongo de OK*), a Japanese internet slang phrase meaning "Japanese, please." It is a playful reply to someone who suddenly switches to a language you didn't ask for.
This plugin is meant for people who use Claude Code in Japanese and keep getting English (or other non-Japanese) replies even though their CLAUDE.md asks for Japanese.

### Installation

Run these commands in Claude Code:

```
/plugin marketplace add KaitoMuraoka/nihongo-de-ok
/plugin install nihongo-de-ok@nihongo-de-ok
```

Requires python3. Only the standard library is used, so there is nothing else to install.

### How it works

A Stop hook inspects Claude's last reply.
If the reply is not in Japanese, the hook blocks the stop and tells Claude to rewrite the same content in Japanese.
The rewritten reply is not checked again, so the hook never loops.

To decide whether a reply is Japanese, the hook first removes code blocks, inline code, and URLs.
It then counts non-Japanese words (runs of two or more non-Japanese letters, in any script) and Japanese characters (hiragana, katakana, and kanji).
A reply is treated as non-Japanese when it has at least 10 non-Japanese words and fewer Japanese characters than non-Japanese words.
Japanese sentences use several characters per word, so a Japanese reply that mentions many identifiers still has more Japanese characters than non-Japanese words.
A reply with at least 20 Japanese characters, less than 10% of which are kana, is treated as Chinese.

### Limitations

- Replies are blocked even when you explicitly ask Claude to answer in English or another non-Japanese language.
- A Japanese reply that is almost all kanji with very little kana, such as a list of place names or terms, may be misjudged as Chinese.
- Subagent replies are not checked.

### Testing

For a quick check of the language detection only, run the self-test:

```
python3 hooks/nihongo-de-ok.py --selftest
```

To also test the hook's input and output and the transcript parsing, run:

```
python3 -m unittest discover -s tests -v
```

GitHub Actions runs the same tests on every push to main and on every pull request.
