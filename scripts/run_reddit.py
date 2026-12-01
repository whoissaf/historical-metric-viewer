"""Uji scraper Reddit: dump ke data/reddit_sample.json."""
import asyncio
import json

from app.scrapers.reddit import scrape_subreddits


async def main() -> None:
    subs = ["SomebodyMakeThis", "AppIdeas", "mildlyinfuriating"]

    points = await scrape_subreddits(
        subs, keywords=None, limit_per_sub=25, sort="hot"
    )
    print(f"\nTotal unik: {len(points)}")
    for p in points[:8]:
        print(f"- [{p.subreddit}] {p.title[:75]}")
        print(f"  {p.url}")

    with open("data/reddit_sample.json", "w", encoding="utf-8") as f:
        json.dump(
            [p.model_dump(mode="json") for p in points],
            f,
            indent=2,
            ensure_ascii=False,
        )
    print("\nsaved -> data/reddit_sample.json")


if __name__ == "__main__":
    asyncio.run(main())
