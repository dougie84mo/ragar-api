import asyncio
import json
import os
from datetime import datetime

from app.db.client import init_database
from app.db.models import Platform, GameTag, Game


DATAREF_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "dataref"))
PLATFORMS_JSON = os.path.join(DATAREF_DIR, "gaming_platforms_seed.json")
TAGS_JSON = os.path.join(DATAREF_DIR, "game_tag_seed.json")


async def seed_platforms() -> int:
    if not os.path.exists(PLATFORMS_JSON):
        print(f"Missing platforms seed file: {PLATFORMS_JSON}")
        return 0
    created = 0
    with open(PLATFORMS_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    for item in data:
        slug = item.get("slug")
        if not slug:
            continue
        existing = await Platform.find_one({"slug": slug})
        if existing:
            continue
        await Platform(**item).save()
        created += 1
    return created


def slugify(name: str) -> str:
    import re
    s = re.sub(r"[^a-zA-Z0-9\-\s]", "", name).strip().lower().replace(" ", "-")
    return re.sub(r"-+", "-", s)


async def seed_tags() -> int:
    if not os.path.exists(TAGS_JSON):
        print(f"Missing tags seed file: {TAGS_JSON}")
        return 0
    created = 0
    with open(TAGS_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    for item in data:
        name = item.get("name")
        if not name:
            continue
        slug = slugify(name)
        existing = await GameTag.find_one({"slug": slug})
        if existing:
            continue
        tag = GameTag(external_id=item.get("id"), name=name, slug=slug, type=item.get("type"))
        await tag.save()
        created += 1
    return created


async def seed_games() -> int:
    # Minimal seed for current titles (uuid is auto-set)
    seeds = [
        {"slug": "destiny2", "name": "Destiny 2"},
        {"slug": "poe", "name": "Path of Exile"},
        {"slug": "poe2", "name": "Path of Exile 2", "status": "beta"},
        {"slug": "diablo4", "name": "Diablo IV"},
        {"slug": "diablo2", "name": "Diablo II: Resurrected"},
        {"slug": "wow", "name": "World of Warcraft"},
        {"slug": "minecraft", "name": "Minecraft"},
    ]
    created = 0
    for item in seeds:
        slug = item["slug"]
        existing = await Game.find_one({"slug": slug})
        if existing:
            continue
        game = Game(**item)
        await game.save()
        created += 1
    return created


async def main():
    await init_database()
    p = await seed_platforms()
    t = await seed_tags()
    g = await seed_games()
    print(f"Seed complete -> platforms: +{p}, tags: +{t}, games: +{g}")


if __name__ == "__main__":
    asyncio.run(main())


