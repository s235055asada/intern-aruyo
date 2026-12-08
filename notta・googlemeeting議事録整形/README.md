# Notta・Google Meet 文字起こし整形

`transcript_cleaner.py` は、NottaまたはGoogle Meetの日本語の文字起こしを読み込み、OpenAI APIで明らかな誤変換を修正するツールです。Nottaの語彙CSVを固有名詞や専門用語の表記の参考に使います。発言者名と時刻は出力時に元の値を使用し、発言本文は口調や相槌をできるだけ残すようモデルに指示します。

## 準備

- Python 3.10以上。追加パッケージのインストールは不要です。
- NottaまたはGoogle Meetの文字起こし（UTF-8の `.txt` または `.docx`）。
- Nottaの語彙CSV（UTF-8）。`表記` のある行を使い、`読み` と `カテゴリ` も参照します。
- OpenAI APIキー。スクリプトは実行時に環境変数 `OPENAI_API_KEY` から読み込みます。

```bash
export OPENAI_API_KEY="ここに自分のAPIキーを設定"
```

## 実行方法

このREADMEと同じフォルダで実行します。ファイル名は手元のものに置き換えてください。

```bash
python3 transcript_cleaner.py \
  --vocab Notta_vocabulary.csv \
  --input meeting.txt \
  --output meeting_cleaned.txt
```

Google MeetのWordファイルなら、`--input meeting.docx` を指定します。文字起こしの形式は自動判定されます。判定が合わないときは `--input-format google-meet` または `--input-format notta` を指定してください。整形結果は `--output` で指定したパスにUTF-8のテキストとして保存されます。

## 主なオプション

| オプション | 動作 |
| --- | --- |
| `--input-format` | `auto`（既定）、`google-meet`、`notta` から選択。 |
| `--model` | 使用するOpenAIモデル。未指定なら環境変数 `OPENAI_MODEL`、それも未設定なら `gpt-4.1-mini`。 |
| `--chunk-size` | 1回のAPI呼び出しに含める発話ブロック数。既定は8。 |
| `--vocab-limit` | 語彙CSVから処理する先頭行数の上限（ヘッダーを除く）。既定は120。 |

## OpenAI APIに送信するデータ

文字起こしから抽出した発言者名・時刻（入力に含まれる場合）・発言本文と、語彙CSVから読み込んだ表記・読み・カテゴリをOpenAI APIに送信します。氏名や機密情報を含む議事録・語彙を扱う場合は、外部サービスへの送信が許可されているか確認し、必要に応じて入力を匿名化してください。

修正は文字起こしのテキストに基づくため、音声を聞かなければ判断できない箇所は残ることがあります。重要な議事録は出力を確認してください。
