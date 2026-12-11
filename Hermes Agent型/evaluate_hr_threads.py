"""Run three HR conversations with the Slack answer path, without posting to Slack."""
import argparse
import time
from pathlib import Path

from hermes_agent import resolve_docs_dir
from slack_bot import SlackBotSettings, SlackHermesBot, format_slack_answer


CASES = (
    ("経理採用を上手く行かせるには？", "面接では何を聞く？ 回答のどこを見ればいい？"),
    ("エンジニアの選考フローをどう改善したらいい？", "その進め方がいいのはなぜ？"),
    ("新人のオンボーディングをどう進める？", "例えば初日に何から始める？"),
)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--api", action="store_true", help="実際の資料とGemini APIで回答を生成する")
    parser.add_argument("--start-case", type=int, choices=(1, 2, 3), default=1)
    args = parser.parse_args()
    if not args.api:
        parser.exit(message="実APIで検証する場合は --api を指定してください。\n")
    bot = SlackHermesBot(SlackBotSettings(
        docs_dir=resolve_docs_dir(None, args.config), search_mode="parallel",
    ))
    bot.refresh_documents()
    for thread, questions in enumerate(CASES):
        if thread + 1 < args.start_case:
            continue
        for question in questions:
            start = time.monotonic()
            try:
                answer = bot.answer(question, "offline-eval", str(thread))
            except Exception as exc:
                print(f"{question}: 失敗 ({type(exc).__name__})", flush=True)
                break
            print(f"{question} ({time.monotonic()-start:.2f}s)\n{format_slack_answer(answer)}\n", flush=True)
