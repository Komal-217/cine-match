"""
Everything about "titles": movies, series and anime together.

TMDB has two separate worlds, "movie" and "tv", and they use different names
for the same thing (a movie has a "title", a series has a "name"). This file
hides that difference, so the frontend always gets one simple shape.

Anime is not a separate type on TMDB. We spot it with a rule:
animation + originally in Japanese = anime.
"""

import re

from backend.tmdb_client import tmdb_get

ANIMATION = 16   # TMDB's id for the genre "Animation"


# ---------- Turning TMDB data into our shape ----------

def label_for(kind, genre_ids, language):
    """The word shown to visitors: Movie, Series or Anime."""
    if ANIMATION in genre_ids and language == "ja":
        return "Anime"
    return "Movie" if kind == "movie" else "Series"


def simplify_card(item, kind):
    """The short version of a title, used in lists."""
    return {
        "id": item["id"],
        "kind": kind,
        "label": label_for(kind, item.get("genre_ids", []), item.get("original_language")),
        "title": item.get("title") or item.get("name") or "Unknown title",
        "date": item.get("release_date") or item.get("first_air_date") or None,
        "rating": item.get("vote_average") or None,
        "votes": item.get("vote_count") or 0,
        "overview": item.get("overview") or None,
        "poster_path": item.get("poster_path"),
    }


def simplify_cast(credits, kind, limit=18):
    cast = []
    for actor in credits.get("cast", [])[:limit]:
        if kind == "movie":
            character = actor.get("character")
        else:
            # In a long series one actor can play several roles.
            names = [role["character"] for role in actor.get("roles", []) if role.get("character")]
            character = ", ".join(names[:2])
        cast.append({
            "name": actor["name"],
            "character": character or None,
            "profile_path": actor.get("profile_path"),
        })
    return cast


# TMDB job name -> the word we show
CREW_JOBS = {
    "Director": "Director",
    "Screenplay": "Writer",
    "Writer": "Writer",
    "Series Composition": "Writer",
    "Novel": "Based on work by",
    "Comic Book": "Based on work by",
    "Original Story": "Based on work by",
    "Producer": "Producer",
    "Director of Photography": "Cinematography",
    "Original Music Composer": "Music",
}


def simplify_crew(details, credits, kind):
    """Group the crew by job: [{"job": "Director", "names": [...]}, ...]"""
    found = {}

    if kind == "tv":
        found["Created by"] = [person["name"] for person in details.get("created_by", [])]

    # Going through CREW_JOBS first keeps the jobs in a sensible order.
    for tmdb_job, our_word in CREW_JOBS.items():
        # One series can have 40 episode directors, so for series we put
        # the people who worked on the most episodes first.
        people = sorted(
            credits.get("crew", []),
            key=lambda person: -person.get("total_episode_count", 0),
        )
        for person in people:
            jobs = [person.get("job")] + [job.get("job") for job in person.get("jobs", [])]
            names = found.setdefault(our_word, [])
            if tmdb_job in jobs and person["name"] not in names:
                names.append(person["name"])

    return [{"job": job, "names": names[:4]} for job, names in found.items() if names]


# ---------- Full details ----------

def get_title(kind, title_id):
    credits_name = "credits" if kind == "movie" else "aggregate_credits"

    details = tmdb_get(f"/{kind}/{title_id}", {
        "language": "en-US",
        # One request that brings everything at once.
        "append_to_response": f"{credits_name},recommendations,external_ids",
    })
    credits = details.get(credits_name, {})
    genres = details.get("genres", [])

    card = simplify_card(details, kind)
    card["label"] = label_for(kind, [g["id"] for g in genres], details.get("original_language"))

    return {
        **card,   # "**" copies everything from card into this new dict
        "tagline": details.get("tagline") or None,
        "backdrop_path": details.get("backdrop_path"),
        "genres": [genre["name"] for genre in genres],
        "runtime": details.get("runtime") or None,
        "seasons": details.get("number_of_seasons"),
        "episodes": details.get("number_of_episodes"),
        "status": details.get("status"),
        "crew": simplify_crew(details, credits, kind),
        "cast": simplify_cast(credits, kind),
        "wikidata_id": details.get("external_ids", {}).get("wikidata_id") or None,
        "next": [
            simplify_card(item, kind)
            for item in details.get("recommendations", {}).get("results", [])[:8]
        ],
    }


# ---------- Search ----------

def plain(text):
    """'The Batman!' -> 'batman', so small differences do not matter."""
    text = re.sub(r"[^\w\s]", "", text.lower()).strip()
    return re.sub(r"^the\s+", "", text)


def search_titles(query):
    """
    Returns the title the person most likely means as "best",
    and everything else as "others".
    """
    data = tmdb_get("/search/multi", {"query": query, "language": "en-US", "page": 1})

    cards = [
        simplify_card(item, item["media_type"])
        for item in data.get("results", [])
        if item.get("media_type") in ("movie", "tv")   # skip people
    ]
    if not cards:
        return {"best": None, "others": []}

    # Several titles can share a name (there are three "Titanic"s).
    # The one with the most votes is nearly always the one people mean.
    same_name = [card for card in cards if plain(card["title"]) == plain(query)]
    best = max(same_name, key=lambda card: card["votes"]) if same_name else cards[0]

    return {"best": best, "others": [card for card in cards if card is not best]}


# ---------- Reviews ----------

def get_reviews(kind, title_id, max_pages=3):
    """Sort reviews by the score their writer gave: good, mixed or bad."""
    groups = {"good": [], "mixed": [], "bad": []}

    for page in range(1, max_pages + 1):
        data = tmdb_get(f"/{kind}/{title_id}/reviews", {"language": "en-US", "page": page})

        for review in data.get("results", []):
            score = review.get("author_details", {}).get("rating")
            text = (review.get("content") or "").replace("\r\n", "\n").strip()
            if not text:
                continue

            if score is None or 5 <= score < 7:
                group = "mixed"
            else:
                group = "good" if score >= 7 else "bad"

            groups[group].append({
                "author": review.get("author") or "Anonymous",
                "score": score,
                "text": re.sub(r"[*_]{1,3}(\S.*?\S)[*_]{1,3}", r"\1", text),   # **bold** -> bold
                "date": (review.get("created_at") or "")[:10] or None,
            })

        if page >= data.get("total_pages", 1):
            break

    return groups


# ---------- Help me choose ----------

# Our genre -> how to ask TMDB for it.
# Series have no "horror" or "romance" genre on TMDB, so there we use keywords.
GENRES = {
    "action":      {"movie": {"with_genres": "28"},    "tv": {"with_genres": "10759"}},
    "adventure":   {"movie": {"with_genres": "12"},    "tv": {"with_genres": "10759"}},
    "comedy":      {"movie": {"with_genres": "35"},    "tv": {"with_genres": "35"}},
    "crime":       {"movie": {"with_genres": "80"},    "tv": {"with_genres": "80"}},
    "documentary": {"movie": {"with_genres": "99"},    "tv": {"with_genres": "99"}},
    "drama":       {"movie": {"with_genres": "18"},    "tv": {"with_genres": "18"}},
    "family":      {"movie": {"with_genres": "10751"}, "tv": {"with_genres": "10751"}},
    "fantasy":     {"movie": {"with_genres": "14"},    "tv": {"with_genres": "10765"}},
    "history":     {"movie": {"with_genres": "36"},    "tv": {"with_keywords": "15126|12995"}},
    "horror":      {"movie": {"with_genres": "27"},    "tv": {"with_keywords": "315058"}},
    "mystery":     {"movie": {"with_genres": "9648"},  "tv": {"with_genres": "9648"}},
    "romance":     {"movie": {"with_genres": "10749"}, "tv": {"with_keywords": "9840"}},
    "scifi":       {"movie": {"with_genres": "878"},   "tv": {"with_genres": "10765"}},
    "thriller":    {"movie": {"with_genres": "53"},    "tv": {"with_keywords": "12565|316362|226769"}},
}

ERAS = {
    "new": ("2020-01-01", None),
    "2000s": ("2000-01-01", "2019-12-31"),
    "classic": (None, "1999-12-31"),
}


def build_filters(kind, anime, genres, era, language, fame):
    """Translate the visitor's answers into TMDB's /discover parameters."""
    date_field = "primary_release_date" if kind == "movie" else "first_air_date"
    params = {"language": "en-US", "include_adult": "false", "page": 1}

    with_genres, with_keywords = [], []
    for genre in genres:
        rule = GENRES[genre][kind]
        with_genres.append(rule.get("with_genres"))
        with_keywords.append(rule.get("with_keywords"))

    if anime:
        with_genres.append(str(ANIMATION))
        params["with_original_language"] = "ja"
    else:
        # Keep anime out, because it has its own answer.
        params["without_keywords"] = "210024"   # TMDB's keyword "anime"
        if language != "any":
            params["with_original_language"] = language

    # A comma means AND. dict.fromkeys removes doubles but keeps the order.
    with_genres = [g for g in dict.fromkeys(with_genres) if g]
    with_keywords = [k for k in dict.fromkeys(with_keywords) if k]
    if with_genres:
        params["with_genres"] = ",".join(with_genres)
    if with_keywords:
        # TMDB cannot mix AND with OR, so with several we use the first id of each.
        params["with_keywords"] = (
            with_keywords[0] if len(with_keywords) == 1
            else ",".join(k.split("|")[0] for k in with_keywords)
        )

    start, end = ERAS.get(era, (None, None))
    if start:
        params[f"{date_field}.gte"] = start
    if end:
        params[f"{date_field}.lte"] = end

    if fame == "hidden":
        # Loved by the few people who saw it.
        params |= {"sort_by": "vote_average.desc", "vote_count.gte": 60,
                   "vote_count.lte": 600, "vote_average.gte": 7}
    else:
        params |= {"sort_by": "vote_count.desc", "vote_count.gte": 100, "vote_average.gte": 6.5}

    return params


def mix(lists):
    """Take one from each list in turn, skipping doubles."""
    result, seen = [], set()
    for position in range(max((len(cards) for cards in lists), default=0)):
        for cards in lists:
            if position < len(cards):
                card = cards[position]
                if (card["kind"], card["id"]) not in seen:
                    seen.add((card["kind"], card["id"]))
                    result.append(card)
    return result


def recommend(want, genres, era, language, fame, limit=12):
    """
    want: "movie", "tv", "anime" or "any"
    First we look for titles matching ALL chosen genres. If there are too few,
    we add titles matching just one of them, and say so with exact=False.
    """
    kinds = [want] if want in ("movie", "tv") else ["movie", "tv"]
    if want == "anime":
        kinds = ["tv", "movie"]   # series first, that is what most anime is

    def discover(chosen):
        return mix([
            [
                simplify_card(item, kind)
                for item in tmdb_get(
                    f"/discover/{kind}",
                    build_filters(kind, want == "anime", chosen, era, language, fame),
                ).get("results", [])
            ]
            for kind in kinds
        ])

    picks = discover(genres)
    exact_count = len(picks)

    if exact_count < 6 and len(genres) > 1:
        picks = mix([picks + mix([discover([genre]) for genre in genres])])

    return {"exact_count": min(exact_count, limit), "picks": picks[:limit]}
