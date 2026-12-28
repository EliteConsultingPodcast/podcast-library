"""Elite Consulting flagship Spreaker shows included in the audiobook library."""

SHOWS = [
    {
        "id": "5835231",
        "short": "Secrets of Success & Wealth",
        "title": "SECRETS OF SUCCESS & WEALTH: Hidden Laws of Money, Power & Success",
        "apple_id": "1797271143",
        "apple": "https://podcasts.apple.com/ca/podcast/secrets-of-success-wealth-hidden-laws-of-money/id1797271143",
        "spotify": "https://open.spotify.com/show/2NNblMHxoxCLs9TtRtr12T",
        "spreaker": "https://www.spreaker.com/show/5835231",
        "feed": "https://www.spreaker.com/show/5835231/episodes/feed",
        "rank": 0,
    },
    {
        "id": "5972993",
        "short": "Napoleon Hill & His Mentors",
        "title": "NAPOLEON HILL & HIS MENTORS: HQ Full Audiobooks",
        "apple_id": "1798525953",
        "apple": "https://podcasts.apple.com/podcast/id1798525953",
        "spotify": "",
        "spreaker": "https://www.spreaker.com/show/5972993",
        "feed": "https://www.spreaker.com/show/5972993/episodes/feed",
        "rank": 1,
    },
    {
        "id": "5979364",
        "short": "The Secret Law of Attraction",
        "title": "THE SECRET LAW OF ATTRACTION: Manifest Wealth, Success & Abundance",
        "apple_id": "1797277038",
        "apple": "https://podcasts.apple.com/podcast/id1797277038",
        "spotify": "",
        "spreaker": "https://www.spreaker.com/show/5979364",
        "feed": "https://www.spreaker.com/show/5979364/episodes/feed",
        "rank": 2,
    },
    {
        "id": "5973394",
        "short": "Titans of Industry",
        "title": "TITANS OF INDUSTRY: Rockefeller, Carnegie, Ford & Men Who Built America",
        "apple_id": "6829176933",
        "apple": "https://podcasts.apple.com/podcast/id6829176933",
        "spotify": "",
        "spreaker": "https://www.spreaker.com/show/5973394",
        "feed": "https://www.spreaker.com/show/5973394/episodes/feed",
        "rank": 3,
    },
    {
        "id": "6436809",
        "short": "The Yogi Path to Inner Mastery",
        "title": "THE YOGI PATH TO INNER MASTERY: Mind Control, Self-Discipline, Detachment & Spiritual Freedom",
        "apple_id": "1808309199",
        "apple": "https://podcasts.apple.com/podcast/id1808309199",
        "spotify": "",
        "spreaker": "https://www.spreaker.com/show/6436809",
        "feed": "https://www.spreaker.com/show/6436809/episodes/feed",
        "rank": 4,
    },
    {
        "id": "5987998",
        "short": "The Secrets of Freemasonry",
        "title": "THE SECRETS OF FREEMASONRY: Ancient Wisdom, Mysticism & Esoteric Philosophy",
        "apple_id": "1894783907",
        "apple": "https://podcasts.apple.com/podcast/id1894783907",
        "spotify": "",
        "spreaker": "https://www.spreaker.com/show/5987998",
        "feed": "https://www.spreaker.com/show/5987998/episodes/feed",
        "rank": 5,
    },
]

SHOW_BY_ID = {s["id"]: s for s in SHOWS}
SHOW_IDS = [s["id"] for s in SHOWS]
# Spreaker original-image hashes for the six show covers. Used when a live
# show lookup is unavailable so homepage cards never fall back to cover art.
SHOW_COVER_HASHES = {
    "f088c022af98a6ed499d1d9474d09300",  # Secrets of Success & Wealth
    "e77b94f1f8b8fcba97d10e771f180367",  # Napoleon Hill & His Mentors
    "04b18860b18d328d6e3f9dcd54013390",  # The Secret Law of Attraction
    "6d4b4d3abe624bfb6c4b6a4d6c26cf40",  # Titans of Industry
    "a3e77d67aa1b6f1a51cf14812fbee679",  # The Yogi Path to Inner Mastery
    "850dc1d222252368211ba31570a5ea6d",  # The Secrets of Freemasonry
}
