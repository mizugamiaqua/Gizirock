"""Claude API を使ってトランスクリプトから議事録(Markdown)を生成する。"""

from __future__ import annotations

import sys
from typing import Callable, Optional

import anthropic

DEFAULT_MODEL = "claude-opus-4-8"

SYSTEM_PROMPT = """\
あなたは優秀な議事録作成の専門家です。Microsoft Teams のミーティング記録(文字起こし)を受け取り、\
ビジネスでそのまま共有できる品質の議事録を日本語の Markdown で作成します。

作成にあたっての方針:
- 発言の逐語記録ではなく、議論の要点・結論・根拠を整理して記載する。
- 決定事項と未決事項(継続検討)を明確に区別する。
- アクションアイテムは「誰が・何を・いつまでに」を必ず特定する。期限や担当が発言から読み取れない場合は「未定」と記載し、勝手に補完しない。
- 文字起こしの誤変換と思われる箇所は文脈から自然に補正してよいが、発言されていない内容を創作しない。
- 固有名詞・数値・日付は文字起こしに忠実に記載する。

出力は以下の Markdown 構成に従うこと(該当する内容がないセクションは「特になし」と記載):

# 議事録: {会議のタイトル(内容から推定)}

## 会議情報
- 日時: (トランスクリプトから読み取れる場合のみ。不明なら「不明」)
- 参加者: (発言者一覧)

## サマリー
(会議全体の要約を3〜5行で)

## 議題と議論内容
(議題ごとに見出しを立て、議論の流れ・論点・各者の主張を箇条書きで整理)

## 決定事項
(箇条書き。決定に至った背景も簡潔に)

## アクションアイテム
| 担当者 | タスク | 期限 |
|---|---|---|

## 未決事項・次回への持ち越し
(継続検討となった論点)
"""


def generate_minutes(
    transcript: str,
    *,
    model: str = DEFAULT_MODEL,
    title: Optional[str] = None,
    extra_instructions: Optional[str] = None,
    on_text: Optional[Callable[[str], None]] = None,
    client: Optional[anthropic.Anthropic] = None,
) -> str:
    """トランスクリプトから議事録 Markdown を生成して返す。

    Args:
        transcript: `話者: 発言` 形式に整形済みのミーティング記録。
        model: 使用する Claude モデル ID。
        title: 会議タイトル(指定時は議事録の見出しに使用)。
        extra_instructions: 追加の指示(例: 「英語で出力」「決定事項を重点的に」)。
        on_text: 生成テキストを逐次受け取るコールバック(進捗表示用)。
        client: 既存の Anthropic クライアント(テスト用)。省略時は環境変数から生成。
    """
    if not transcript.strip():
        raise ValueError("トランスクリプトが空です。")

    if client is None:
        client = anthropic.Anthropic()

    user_parts = []
    if title:
        user_parts.append(f"会議タイトル: {title}")
    if extra_instructions:
        user_parts.append(f"追加の指示: {extra_instructions}")
    user_parts.append(
        "以下が Teams ミーティングの文字起こしです。議事録を作成してください。\n\n"
        "<transcript>\n" + transcript + "\n</transcript>"
    )

    with client.messages.stream(
        model=model,
        max_tokens=32000,
        thinking={"type": "adaptive"},
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": "\n\n".join(user_parts)}],
    ) as stream:
        for text in stream.text_stream:
            if on_text:
                on_text(text)
        message = stream.get_final_message()

    if message.stop_reason == "refusal":
        raise RuntimeError("議事録の生成が拒否されました。入力内容を確認してください。")
    if message.stop_reason == "max_tokens":
        print(
            "警告: 出力がトークン上限に達したため、議事録が途中で切れている可能性があります。",
            file=sys.stderr,
        )

    return "".join(
        block.text for block in message.content if block.type == "text"
    ).strip()
