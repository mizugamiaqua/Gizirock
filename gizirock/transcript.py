"""Teams のミーティング記録(トランスクリプト)ファイルの読み込み・整形。

対応フォーマット:
    - .vtt  : Teams / Stream からダウンロードした WebVTT トランスクリプト
    - .docx : Teams の「トランスクリプトをダウンロード」で得られる Word ファイル
              (python-docx がインストールされている場合のみ)
    - .txt  : プレーンテキスト(チャットのコピペなど)
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

# WebVTT のタイムスタンプ行 (例: "00:00:03.500 --> 00:00:07.000")
_VTT_TIMING_RE = re.compile(
    r"^(?P<start>\d{1,2}:\d{2}(?::\d{2})?\.\d{3})\s+-->\s+(?P<end>\d{1,2}:\d{2}(?::\d{2})?\.\d{3})"
)
# 話者タグ (例: "<v 田中 太郎>おはようございます。</v>")
_VTT_VOICE_RE = re.compile(r"<v(?:\.[^ >]*)?\s+(?P<speaker>[^>]+)>(?P<text>.*?)(?:</v>)?$", re.DOTALL)
# その他の VTT 装飾タグを除去
_VTT_TAG_RE = re.compile(r"</?[^>]+>")


@dataclass
class Segment:
    """発言1件分。"""

    speaker: str
    text: str
    start: str = ""


def load_transcript(path: str | Path) -> str:
    """トランスクリプトファイルを読み込み、`話者: 発言` 形式のテキストに整形して返す。"""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"ファイルが見つかりません: {path}")

    suffix = path.suffix.lower()
    if suffix == ".vtt":
        segments = parse_vtt(path.read_text(encoding="utf-8-sig"))
        return format_segments(segments)
    if suffix == ".docx":
        return _load_docx(path)
    # .txt やその他はそのまま扱う
    return path.read_text(encoding="utf-8-sig").strip()


def parse_vtt(content: str) -> list[Segment]:
    """WebVTT 形式のトランスクリプトを解析して発言リストを返す。"""
    segments: list[Segment] = []
    current_start = ""
    in_cue = False
    cue_lines: list[str] = []

    def flush() -> None:
        nonlocal cue_lines
        if not cue_lines:
            return
        raw = " ".join(cue_lines).strip()
        cue_lines = []
        if not raw:
            return
        m = _VTT_VOICE_RE.search(raw)
        if m:
            speaker = m.group("speaker").strip()
            text = _VTT_TAG_RE.sub("", m.group("text")).strip()
        else:
            speaker = ""
            text = _VTT_TAG_RE.sub("", raw).strip()
        if text:
            segments.append(Segment(speaker=speaker, text=text, start=current_start))

    for line in content.splitlines():
        stripped = line.strip()
        if not stripped:
            flush()
            in_cue = False
            continue
        if stripped.upper().startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        m = _VTT_TIMING_RE.match(stripped)
        if m:
            flush()
            current_start = m.group("start")
            in_cue = True
            continue
        if in_cue:
            cue_lines.append(stripped)
        # cue 識別子行(タイムスタンプ直前の UUID など)は無視する
    flush()
    return segments


def format_segments(segments: list[Segment]) -> str:
    """同一話者の連続する発言をまとめ、`話者: 発言` 形式のテキストにする。"""
    lines: list[str] = []
    prev_speaker: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        if buffer:
            name = prev_speaker or "(不明な話者)"
            lines.append(f"{name}: {' '.join(buffer)}")
            buffer.clear()

    for seg in segments:
        if seg.speaker != prev_speaker:
            flush()
            prev_speaker = seg.speaker
        buffer.append(seg.text)
    flush()
    return "\n".join(lines)


def extract_speakers(segments: list[Segment]) -> list[str]:
    """発言リストから話者名の一覧を(登場順で)返す。"""
    seen: dict[str, None] = {}
    for seg in segments:
        if seg.speaker:
            seen.setdefault(seg.speaker, None)
    return list(seen)


def _load_docx(path: Path) -> str:
    try:
        import docx  # type: ignore[import-untyped]
    except ImportError as exc:
        raise RuntimeError(
            ".docx を読み込むには python-docx が必要です。"
            " `pip install gizirock[docx]` または `pip install python-docx` を実行してください。"
        ) from exc

    document = docx.Document(str(path))
    paragraphs = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    return "\n".join(paragraphs)
