"""gizirock コマンドラインインターフェース。"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import __version__
from .minutes import DEFAULT_MODEL, generate_minutes
from .transcript import load_transcript


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gizirock",
        description="Teams のミーティング記録(トランスクリプト)から議事録を自動生成します。",
        epilog=(
            "例:\n"
            "  gizirock meeting.vtt                        # 議事録を標準出力へ\n"
            "  gizirock meeting.vtt -o minutes.md          # ファイルへ保存\n"
            "  gizirock meeting.docx -t \"週次定例\"          # タイトルを指定\n"
            "  gizirock notes.txt -i \"決定事項を重点的に\"   # 追加指示を渡す\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "input",
        help="トランスクリプトファイル (.vtt / .docx / .txt)",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="議事録の出力先ファイル (省略時は標準出力)",
    )
    parser.add_argument(
        "-t",
        "--title",
        help="会議タイトル (省略時は内容から推定)",
    )
    parser.add_argument(
        "-i",
        "--instructions",
        help="議事録作成への追加指示 (例: 「英語で出力して」)",
    )
    parser.add_argument(
        "-m",
        "--model",
        default=DEFAULT_MODEL,
        help=f"使用する Claude モデル ID (デフォルト: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="生成中の逐次表示を抑制する",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if not os.environ.get("ANTHROPIC_API_KEY") and not os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        # `ant auth login` のプロファイルでも動作するため、警告に留める
        print(
            "注意: ANTHROPIC_API_KEY が設定されていません。"
            "API キーまたは `ant auth login` の認証情報が必要です。",
            file=sys.stderr,
        )

    try:
        transcript = load_transcript(args.input)
    except (FileNotFoundError, RuntimeError) as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 1

    if not transcript.strip():
        print("エラー: トランスクリプトが空です。", file=sys.stderr)
        return 1

    # 出力先がファイルのときだけ、進捗として標準エラーに逐次表示する
    show_progress = not args.quiet
    stream_to_stderr = bool(args.output)

    def on_text(text: str) -> None:
        if not show_progress:
            return
        target = sys.stderr if stream_to_stderr else sys.stdout
        target.write(text)
        target.flush()

    try:
        minutes = generate_minutes(
            transcript,
            model=args.model,
            title=args.title,
            extra_instructions=args.instructions,
            on_text=on_text,
        )
    except Exception as exc:  # API エラーはユーザー向けに整形して表示
        print(f"\nエラー: 議事録の生成に失敗しました: {exc}", file=sys.stderr)
        return 1

    if show_progress:
        (sys.stderr if stream_to_stderr else sys.stdout).write("\n")

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(minutes + "\n", encoding="utf-8")
        print(f"議事録を保存しました: {out_path}", file=sys.stderr)
    elif args.quiet:
        print(minutes)

    return 0


if __name__ == "__main__":
    sys.exit(main())
