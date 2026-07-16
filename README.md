# Gizirock

Microsoft Teams のミーティング記録(トランスクリプト)から、AI(Claude)で議事録を自動生成する CLI ツールです。

Teams からダウンロードした文字起こしファイルを渡すだけで、以下の構成の議事録(Markdown)が生成されます。

- 会議情報(日時・参加者)
- サマリー
- 議題と議論内容
- 決定事項
- アクションアイテム(担当者・タスク・期限の表)
- 未決事項・次回への持ち越し

## 対応フォーマット

| 形式 | 説明 |
|---|---|
| `.vtt` | Teams / Stream からダウンロードできる WebVTT トランスクリプト(話者名付き) |
| `.docx` | Teams の「トランスクリプトをダウンロード」で得られる Word ファイル(要 `python-docx`) |
| `.txt` | プレーンテキスト(会議メモやチャットのコピペなど) |

## インストール

```bash
pip install .
# .docx も読み込む場合
pip install .[docx]
```

## 事前準備(APIキー)

Anthropic の API キーを環境変数に設定します。

```bash
export ANTHROPIC_API_KEY="sk-ant-..."
```

(`ant auth login` でログイン済みの環境では設定不要です)

## 使い方

```bash
# 議事録を標準出力に生成
gizirock meeting.vtt

# ファイルに保存(生成中の内容は逐次表示されます)
gizirock meeting.vtt -o minutes.md

# 会議タイトルを指定
gizirock meeting.vtt -t "週次定例 2026-07-16" -o minutes.md

# 追加指示を渡す
gizirock meeting.vtt -i "決定事項とアクションアイテムを重点的に" -o minutes.md
```

### Teams からトランスクリプトを取得するには

1. Teams で会議のレコーディング/トランスクリプション(文字起こし)を有効にして会議を実施
2. 会議チャットまたは「レコーディングと文字起こし」タブからトランスクリプトをダウンロード(`.vtt` または `.docx`)
3. ダウンロードしたファイルを `gizirock` に渡す

### オプション一覧

| オプション | 説明 |
|---|---|
| `-o, --output` | 議事録の出力先ファイル(省略時は標準出力) |
| `-t, --title` | 会議タイトル(省略時は内容から推定) |
| `-i, --instructions` | 議事録作成への追加指示 |
| `-m, --model` | 使用する Claude モデル ID(デフォルト: `claude-opus-4-8`) |
| `-q, --quiet` | 生成中の逐次表示を抑制 |

## サンプル

リポジトリに含まれるサンプルで動作を確認できます。

```bash
gizirock examples/sample_meeting.vtt
```

## Python から使う

```python
from gizirock.transcript import load_transcript
from gizirock.minutes import generate_minutes

transcript = load_transcript("meeting.vtt")
minutes = generate_minutes(transcript, title="週次定例")
print(minutes)
```

## テスト

```bash
python -m unittest discover tests -v
```

(パーサーのユニットテストのみ。API キーは不要です)
