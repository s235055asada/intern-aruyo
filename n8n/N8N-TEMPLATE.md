# n8n テンプレート

`meet-hermes.n8n.json` を n8n の Import from File で新規ワークフローに読み込む。既存の文字起こしプログラムから、Webhook に JSON を POST する構成。

```json
{"meeting_id":"example-001","meeting_date":"2026-12-08","title":"例：定例会議","transcript":"ここに文字起こし本文"}
```

1. 「文字起こしWebhook」に Header Auth を割り当て、送信側にも同じヘッダーを設定する。
2. 「入力確認・保存先設定」の `driveFolderId` に対象の Drive フォルダIDを設定する。テンプレートでは空欄。
3. OpenAI ノードに Authorization ヘッダー用の Credential を割り当て、Google の3ノードに Docs と Drive にアクセスできる認証を割り当てる。
4. Data Table に conference_id、meeting_date、title、status、document_url の文字列列を作成し、最後のノードでテーブルと列の割り当てを確認する。
5. 同じ Drive フォルダを Hermes の読み込み元に指定する。[Hermes 起動手順](README.md)。
6. テストWebhookで架空の文字起こしを1件流して、Drive保存・行登録・Hermesからの検索を確認してから公開する。同じリクエストを再送すると別の議事録が作成されるため、テストには毎回新しいIDを使う。
