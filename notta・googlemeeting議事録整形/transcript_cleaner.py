#!/usr/bin/env python3
"""
Simple AI transcript cleaner.

Usage:
  OPENAI_API_KEY=... python3 transcript_cleaner.py \
    --vocab /path/to/Notta_vocabulary.csv \
    --input /path/to/google_meet_notes.docx \
    --output /path/to/meeting_cleaned.txt
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree


SPEAKER_LINE = re.compile(r"^(.+?)\s+(\d{1,2}:\d{2}(?::\d{2})?)\s*$")
TIMESTAMP_LINE = re.compile(r"^(\d{1,2}:\d{2}(?::\d{2})?)$")
GOOGLE_SPEAKER_LINE = re.compile(r"^(.+?)[：:]\s*(.*)$")
GOOGLE_TRANSCRIPT_END = re.compile(
    r"^\d{1,2}:\d{2}(?::\d{2})?\s+より後に文字起こしが終了しました$"
)


@dataclass
class Block:
    header: str
    body: str


def read_vocab(path: Path, limit: int = 120) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    cleaned: list[dict[str, str]] = []
    for row in rows[:limit]:
        reading = (row.get("読み") or "").strip()
        spelling = (row.get("表記") or "").strip()
        category = (row.get("カテゴリ") or "").strip()
        if spelling:
            cleaned.append({"reading": reading, "spelling": spelling, "category": category})
    return cleaned


def read_docx_text(path: Path) -> str:
    """Extract paragraph and table-cell text from a DOCX using only stdlib."""
    with zipfile.ZipFile(path) as archive:
        xml = archive.read("word/document.xml")
    root = ElementTree.fromstring(xml)
    namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    lines: list[str] = []
    for paragraph in root.iter(f"{namespace}p"):
        text = "".join(node.text or "" for node in paragraph.iter(f"{namespace}t"))
        lines.append(text)
    return "\n".join(lines)


def read_input_text(path: Path) -> str:
    if path.suffix.lower() == ".docx":
        return read_docx_text(path)
    return path.read_text(encoding="utf-8-sig")


def isolate_google_meet_transcript(text: str) -> str:
    """Discard Gemini's summary and retain the transcript section when present."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    for index, line in enumerate(lines):
        if line.strip().endswith("- 文字起こし"):
            return "\n".join(lines[index + 1 :])
    return text


def split_google_meet_blocks(text: str) -> list[Block]:
    lines = isolate_google_meet_transcript(text).splitlines()
    blocks: list[Block] = []
    current_time = ""
    current: Block | None = None

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue
        if GOOGLE_TRANSCRIPT_END.match(line):
            break
        timestamp = TIMESTAMP_LINE.match(line)
        if timestamp:
            current_time = timestamp.group(1)
            current = None
            continue
        speaker = GOOGLE_SPEAKER_LINE.match(line)
        if speaker:
            name, body = speaker.groups()
            header = f"{name.strip()} {current_time}".strip()
            current = Block(header=header, body=body.strip())
            blocks.append(current)
            continue
        if current is not None:
            current.body = f"{current.body}\n{line}".strip()

    return blocks


def detect_input_format(text: str) -> str:
    if "- 文字起こし" in text:
        return "google-meet"
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    timestamp_count = sum(bool(TIMESTAMP_LINE.match(line)) for line in lines)
    google_speaker_count = sum(bool(GOOGLE_SPEAKER_LINE.match(line)) for line in lines)
    if timestamp_count and google_speaker_count:
        return "google-meet"
    return "notta"


def parse_transcript(text: str, input_format: str) -> list[Block]:
    resolved_format = detect_input_format(text) if input_format == "auto" else input_format
    if resolved_format == "google-meet":
        return split_google_meet_blocks(text)
    return split_blocks(text)


def split_blocks(text: str) -> list[Block]:
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    blocks: list[Block] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if SPEAKER_LINE.match(line):
            header = line.strip()
            i += 1
            body_lines: list[str] = []
            while i < len(lines) and not SPEAKER_LINE.match(lines[i]):
                body_lines.append(lines[i])
                i += 1
            body = "\n".join(body_lines).strip()
            blocks.append(Block(header=header, body=body))
        else:
            if line.strip():
                blocks.append(Block(header="", body=line.strip()))
            i += 1
    return blocks


def render_blocks(blocks: list[Block]) -> str:
    parts: list[str] = []
    for block in blocks:
        if block.header:
            parts.append(f"{block.header}\n{block.body}".rstrip())
        else:
            parts.append(block.body.rstrip())
    return "\n\n".join(parts).rstrip() + "\n"


def make_prompt(blocks: list[Block], vocab: list[dict[str, str]]) -> str:
    payload = [
        {"id": i, "header": block.header, "text": block.body}
        for i, block in enumerate(blocks)
    ]
    return json.dumps(
        {
            "task": "Japanese speech-to-text cleanup",
            "rules": [
                "明らかな文字起こし誤変換だけを修正してください。",
                "話し言葉、言い淀み、相槌、個人の口調はできるだけ残してください。",
                "意味を補いすぎたり、要約したり、丁寧な文章に書き換えたりしないでください。",
                "発話者名と時刻を変えないでください。",
                "語彙リストの表記は固有名詞・専門用語の候補として優先してください。",
                "確信が低い箇所は無理に修正せず、元の文を残してください。",
                "返答はJSONだけにしてください。説明文やMarkdownは不要です。",
            ],
            "vocabulary": vocab,
            "input_blocks": payload,
            "output_schema": {
                "blocks": [
                    {"id": "input id", "header": "unchanged header", "text": "cleaned text"}
                ]
            },
        },
        ensure_ascii=False,
    )


def call_openai(prompt: str, model: str, timeout: int, max_retries: int) -> dict:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is not set.")

    body = {
        "model": model,
        "input": [
            {
                "role": "system",
                "content": (
                    "You clean Japanese meeting transcripts. "
                    "Return valid JSON only. Preserve the speaker's colloquial style."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "text": {"format": {"type": "json_object"}},
    }
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(
        "https://api.openai.com/v1/responses",
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    for attempt in range(max_retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as res:
                response = json.loads(res.read().decode("utf-8"))
            text = extract_response_text(response)
            return json.loads(text)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
            if attempt >= max_retries:
                raise RuntimeError(f"OpenAI API request failed: {exc}") from exc
            time.sleep(2**attempt)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"Model returned invalid JSON: {exc}") from exc
    raise RuntimeError("OpenAI API request failed.")


def extract_response_text(response: dict) -> str:
    if "output_text" in response:
        return response["output_text"]

    chunks: list[str] = []
    for item in response.get("output", []):
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"} and "text" in content:
                chunks.append(content["text"])
    if chunks:
        return "".join(chunks)
    raise RuntimeError("Could not find text in OpenAI response.")


def clean_blocks(
    blocks: list[Block],
    vocab: list[dict[str, str]],
    model: str,
    chunk_size: int,
    timeout: int,
    max_retries: int,
) -> list[Block]:
    cleaned = list(blocks)
    total = len(blocks)
    for start in range(0, total, chunk_size):
        chunk = blocks[start : start + chunk_size]
        prompt = make_prompt(chunk, vocab)
        result = call_openai(prompt, model=model, timeout=timeout, max_retries=max_retries)
        returned = {int(item["id"]): item for item in result.get("blocks", [])}
        for local_id, original in enumerate(chunk):
            item = returned.get(local_id)
            if not item:
                continue
            cleaned[start + local_id] = Block(
                header=original.header,
                body=str(item.get("text", original.body)).strip(),
            )
        print(f"cleaned {min(start + chunk_size, total)}/{total}", file=sys.stderr)
    return cleaned


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Clean Google Meet or Notta Japanese transcripts with AI.")
    parser.add_argument("--vocab", required=True, type=Path, help="Notta vocabulary CSV path")
    parser.add_argument("--input", required=True, type=Path, help="Transcript .docx or .txt path")
    parser.add_argument("--output", required=True, type=Path, help="Cleaned txt output path")
    parser.add_argument(
        "--input-format",
        choices=("auto", "google-meet", "notta"),
        default="auto",
        help="Input format (default: auto detection)",
    )
    parser.add_argument("--model", default=os.environ.get("OPENAI_MODEL", "gpt-4.1-mini"))
    parser.add_argument("--chunk-size", type=int, default=8, help="Number of utterance blocks per API call")
    parser.add_argument("--vocab-limit", type=int, default=120, help="Max vocabulary rows to include")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--max-retries", type=int, default=2)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    vocab = read_vocab(args.vocab, limit=args.vocab_limit)
    text = read_input_text(args.input)
    blocks = parse_transcript(text, args.input_format)
    if not blocks:
        raise RuntimeError("No transcript blocks were found.")

    cleaned = clean_blocks(
        blocks,
        vocab=vocab,
        model=args.model,
        chunk_size=args.chunk_size,
        timeout=args.timeout,
        max_retries=args.max_retries,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_blocks(cleaned), encoding="utf-8")
    print(f"saved: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
