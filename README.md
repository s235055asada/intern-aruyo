# intern-aruyo

`20261117`ブランチでは、`--search parallel`によるBM25とGBrainの並行検索を検証しています。
結果と制約は[並行検索の実験記録](./Hermes%20Agent型/GBRAIN_PARALLEL.md)を参照してください。

会議ログの前処理、検索、根拠付き回答、Slack連携を行うコードです。
「Hermes Agent型」は独自実装の名称で、外部のHermes Agent本体は使用していません。

## 共同開発での担当範囲（@iwashita0703）

- [会議ログのデータベース作成](./データベース例/)
- [Google Meet・Nottaの文字起こし整形プログラムの実装](./notta・googlemeeting議事録整形/)
- [n8nを使った各処理の連携](./n8n/)
- [RAG型プログラム](./RAG型/)の一部実装
- GBrainの一部実装

## 構成

- `Hermes Agent型/`: 会議ログの検索・回答、Slack Socket Mode Bot、評価スクリプト、単体テスト
- `RAG型/`: 会議テキストの整形・分割・タグ付けのコード

APIキー、Slackトークン、会議原文、実データを含む評価質問・評価レポート、
検索キャッシュ、実行ログは含めていません。
評価スクリプトを使う場合は、権限のある評価データを別途用意してください。

## Slack Botの起動

Python 3.11以降を使用します。PowerShellでリポジトリのフォルダを開いて実行します。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install slack-bolt
cd "Hermes Agent型"

$env:GEMINI_API_KEY="取得したGemini APIキー"
$env:SLACK_BOT_TOKEN="取得したBot User OAuth Token"
$env:SLACK_APP_TOKEN="取得したApp-Level Token"
$env:SLACK_CHANNEL_ID="対象チャンネルID"

python .\slack_bot.py
```

会議ログの`.txt`または`.md`は、リポジトリ直下に作成した`MD`フォルダへ配置します。
Google Drive同期フォルダを読む場合は、`Hermes Agent型/config.json`の
`local_docs_dir`を、そのPCのフォルダパスへ変更してください。

Slack Appの作成・権限・招待手順は
[SLACK_SETUP.md](./Hermes%20Agent型/SLACK_SETUP.md)を参照してください。
稼働させるPCまたはサーバーが必要です。n8n Cloudへの移行は未実装です。

## 現在の動作

- ローカルBM25検索を既定として使用。GBrainは任意の検索方式
- 資料を起動時にメモリへ読み込み、24時間経過後の質問をきっかけにバックグラウンド更新
- 回答生成は既定でGemini Flash-Liteを使用。回答待機上限は16秒
- 相談には会議に基づく具体策を中心に、一般知識の補足を区別して会話調で回答
- Slackには通常は回答だけを表示。参照ファイル名は同じスレッドで聞かれた場合に返す

他の検索方式やOpenAIを使う場合は、各フォルダの`requirements.txt`にある追加依存関係を導入してください。
API料金は利用するプロジェクト・プランの設定に依存します。

## テスト

```powershell
cd "Hermes Agent型"
python -X utf8 -B -m unittest -q
```

テストは外部APIや会議原文を必要としません。実APIの速度検証は、資料とAPIキーを設定したうえで実行します。

```powershell
python -X utf8 -B evaluate_advice_speed.py --api
```

## フォルダ案内：会議資料を作る・整える・試す

| フォルダ | 入っているもの | 使う場面 |
| --- | --- | --- |
| [n8n](./n8n/) | 文字起こしから議事録を作ってGoogle Driveに保存する設定ファイル（`meet-hermes.n8n.json`）と、保存した議事録を検索用に取り込むスクリプト（`run.sh`、`slack_sync.py`） | 会議のたびに手作業で議事録を保存・コピーする手間を減らしたいとき。[テンプレートの設定手順](./n8n/N8N-TEMPLATE.md)から始めます。 |
| [Notta・Google Meet議事録整形](./notta・googlemeeting議事録整形/) | 文字起こしの誤変換を修正する `transcript_cleaner.py` と使い方のREADME | 発言者と時刻を残したまま、文字起こしを読みやすくしたいとき。文字起こしと、固有名詞などの正しい表記を載せた語彙CSVを用意します。要約ではなく、発言本文を整えるツールです。 |
| [データベース例](./データベース例/) | `会議ログ/` にある架空の議事録「問い合わせ対応の見直し」「問い合わせ対応の振り返り」の2件と、質問例を載せたREADME | 実際の社内資料を使わずに検索を試したいとき。「データベース」といっても、中身はそのまま開いて読めるMarkdownファイルです。 |

## 初めて使う人へ：まずは架空の議事録で試す

このシステムでできるのは、過去の会議資料を一つずつ開かずに、日本語で質問することです。まずは「問い合わせへの初回返信の目標は？」と聞いてみましょう。Slack、Google Drive、n8nはまだ設定しなくて大丈夫です。

Python 3.11以降を用意し、上の「Slack Botの起動」の例にある `GEMINI_API_KEY` だけをPowerShellで設定します。キーはREADMEや会議資料には書きません。**このREADMEがあるフォルダ**で、次の1行を実行してください。

```powershell
python ".\Hermes Agent型\hermes_agent.py" "問い合わせへの初回返信の目標は？" --docs-dir ".\データベース例\会議ログ" --search keyword --provider gemini
```

`--docs-dir` は「どのフォルダの資料を探すか」の指定です。この例では[架空の議事録2件](./データベース例/会議ログ/)だけを使います。期待する答えは「翌営業日まで」です。回答の言い回しではなく、元の議事録と意味が合っているかを確認してください。この例は回答生成のためにGemini APIを呼びます。

## 実際の会議ではどう使う？

1. **資料を用意する。** すでに議事録があれば、そのまま検索用フォルダに置けます。文字起こしに誤変換が多い場合は、[Notta・Google Meet用の整形ツール](./notta・googlemeeting議事録整形/README.md)で、発言者と時刻を残したまま本文を修正できます。
2. **議事録の保存を自動化する（任意）。** [n8nテンプレート](./n8n/N8N-TEMPLATE.md)は、受け取った文字起こしをOpenAIで議事録にまとめ、Google Driveに保存します。n8nの表は「どの議事録をどこに保存したか」を記録する台帳です。質問に答えるために読むのは、表ではなく議事録の本文です。
3. **質問して、資料を探す。** 例えばSlackで「エンジニアの選考フロー、どう進めたらいい？」と聞くと、Botはまず議事録から関連箇所を探し、それを材料に回答を作ります。この「先に資料を探してからAIが答える」方式をRAGと呼びます。提案は過去の決定事項とは限りません。根拠を確認したいときは、同じスレッドで「どのファイルを参考にした？」と聞けます。

**どの手順を選ぶか：** 手元の資料でSlack Botを動かすなら、上の「Slack Botの起動」を使います。n8nがDriveに保存した議事録を自動で取り込むなら、[Drive同期版の起動手順](./n8n/README.md)を使います。後者は議事録を実行環境にコピーして検索し、回答生成にはOpenAIを使います。どちらもSlackで常時応答させるには、Botを動かすPCまたはサーバーが必要です。

実際の会議資料では、文字起こしや検索結果の一部が外部のAIサービスに送られます。社内の利用ルールと、回答が投稿されるSlackチャンネルの参加者を確認してから使ってください。
