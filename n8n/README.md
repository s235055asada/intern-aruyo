# n8n議事録をHermes Agentで検索

既存のn8nがGoogle Driveに保存した議事録を、指定リポジトリのHermes Agent型で検索する。n8nのData Tableは引き続き管理用。検索元はDrive内の専用出力フォルダ。

## 起動

このフォルダから操作する。実行環境には Python 3.11以上、Git、Driveに接続済みのrcloneが必要。

```sh
git clone --filter=blob:none --no-checkout https://github.com/iwashita0703/intern-aruyo.git .runtime/intern-aruyo
git -C .runtime/intern-aruyo sparse-checkout set 'Hermes Agent型'
git -C .runtime/intern-aruyo checkout --detach 09bce3d40e612cd739c722fa03900ce57bfa8cfe
python3 -m venv .runtime/venv
.runtime/venv/bin/python -m pip install -r '.runtime/intern-aruyo/Hermes Agent型/requirements.txt'
```

上記は新規環境用。このMacに準備済みの場合は省略できる。

1. n8n「Drive攇定フォルダへ移動」と同じ、議事録専用のフォルダを指定する。例として `export MEET_DRIVE_SOURCE='gdrive:Meet議事録'` 。Googleドキュメントはtxtとしてローカルに同期される。
2. まず `bash run.sh sync` で取り込み、`.runtime/docs` に議事録が入ることを確認する。同期先はこの連携専用で、Drive側から消えた対象ファイルはローカル側の同期コピーからも消える。
3. 実行環境に `OPENAI_API_KEY` を設定し、`bash run.sh chat` でCLIの質問を試す。
4. Slackで使う場合は指定リポジトリのSocket Mode手順でアプリを設定する。対象の限定チャンネルにBotを招待し、`SLACK_BOT_TOKEN`、`SLACK_APP_TOKEN`、`SLACK_CHANNEL_ID` を環境変数に設定して `bash run.sh slack` を実行する。[Slack設定手順](https://github.com/iwashita0703/intern-aruyo/blob/main/Hermes%20Agent%E5%9E%8B/SLACK_SETUP.md)

Slack版は起動時に同期する。前回読み込みから5分以上経過した後の質問でバックグラウンド更新を開始するため、直後の回答は更新前の資料を参照する場合がある。Slackで常時使う場合は、起動コマンドを常時稼働する環境で実行する。検索で選ばれた議事録の抜粋は回答生成のためOpenAI APIに送られ、回答は指定Slackチャンネルに表示される。
