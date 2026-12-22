
import logging
import os
import time

import httpx

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("cinematch.tmdb")

TMDB_ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN")

BASE_URL = "https://api.themoviedb.org/3"


# ---- Timeout budget ----
# One attempt may wait at most 4s to connect and 8s for the answer.
# TMDB normally answers in under 1-2 seconds, so this is plenty.
TIMEOUT = httpx.Timeout(8.0, connect=4.0)

# ---- Retries ----
# This network often cuts new connections, but each cut only costs about 0.2s.
# So we try up to 6 times, waiting a little longer between each try.
MAX_ATTEMPTS = 6
RETRY_WAITS = [0.2, 0.4, 0.8, 1.0, 1.0]   # seconds to wait after each failed try

# Slow failures (timeouts) are different: 6 of those would take over a minute.
# So we do not start another try once this many seconds have passed.
RETRY_BUDGET = 25

# Worst case: 25s + 1s of waiting + one last try of 12s = about 38s.
# The websites wait 45s, so the backend always gives up first
# and can send its clear error message ("Unable to connect to TMDB").

# Some TMDB answers are worth retrying too: 429 = "too many requests",
# 5xx = TMDB's own server had a problem. A 404 or 401 will never get
# better by retrying, so those fail straight away.
RETRY_STATUS_CODES = {429, 500, 502, 503, 504}


# ---- One shared client, IPv4 only ----
# TMDB has both IPv6 and IPv4 addresses. On this network IPv6 does not work,
# and the computer tried all 8 IPv6 addresses first (4s each = 32s wasted!)
# before using IPv4, which connects in under half a second.
# local_address="0.0.0.0" means "send from my IPv4 address", so only IPv4 is used.
#
# Reusing one Client (instead of httpx.get each time) also keeps the
# connection to TMDB open between requests, so later requests are faster.
client = httpx.Client(
    transport=httpx.HTTPTransport(
        local_address="0.0.0.0",
        # Keep unused connections open for 60s (normally 5s). This network
        # sometimes cuts NEW connections, so we want to open fewer of them.
        limits=httpx.Limits(max_keepalive_connections=10, keepalive_expiry=60),
    ),
    timeout=TIMEOUT,
)


def tmdb_get(endpoint, params=None):

    if not TMDB_ACCESS_TOKEN:
        raise ValueError("TMDB access token not found!")

    url = f"{BASE_URL}{endpoint}"

    headers = {
        "Authorization": f"Bearer {TMDB_ACCESS_TOKEN}",
        "accept": "application/json"
    }

    start = time.monotonic()   # a stopwatch: only differences matter

    for attempt in range(1, MAX_ATTEMPTS + 1):

        is_last_attempt = attempt == MAX_ATTEMPTS

        try:
            response = client.get(url, headers=headers, params=params)

            if time.monotonic() - start > RETRY_BUDGET:
                is_last_attempt = True

            if response.status_code in RETRY_STATUS_CODES and not is_last_attempt:
                logger.warning(
                    "TMDB returned %s (try %s of %s), retrying...",
                    response.status_code, attempt, MAX_ATTEMPTS
                )
                time.sleep(RETRY_WAITS[attempt - 1])
                continue   # jump to the next loop round = next try

            # Errors like 404 raise here and are NOT retried.
            response.raise_for_status()

            return response.json()

        # TransportError = the network failed: could not connect,
        # connection cut (your WinError 10054), or a timeout.
        except httpx.TransportError as error:

            if is_last_attempt or time.monotonic() - start > RETRY_BUDGET:
                raise   # give up: api.py turns this into a 503

            logger.warning(
                "Network problem talking to TMDB (try %s of %s): %r. Retrying...",
                attempt, MAX_ATTEMPTS, error
            )
            time.sleep(RETRY_WAITS[attempt - 1])


def search_movies(query):

    params = {
        "query": query,
        "language": "en-US",
        "page": 1
    }

    return tmdb_get("/search/movie", params)


def get_movie_details(movie_id):

    params = {
        "language": "en-US",
        # Ask TMDB to include the cast & crew in the same response (one request, not two).
        "append_to_response": "credits"
    }

    return tmdb_get(f"/movie/{movie_id}", params)


def simplify_movie(details, max_cast=12):
    """
    TMDB sends back a huge JSON object. Keep only what our website shows.

    'details' is the dict returned by get_movie_details().
    """

    # "credits" holds two lists: "cast" (actors) and "crew" (everyone else).
    # .get(..., {}) gives an empty dict instead of crashing if it is missing.
    credits = details.get("credits", {})

    # List comprehension: build a new list from another list, with a filter.
    # Read it as: "the name of each crew person whose job is Director".
    directors = [
        person["name"]
        for person in credits.get("crew", [])
        if person.get("job") == "Director"
    ]

    # TMDB already sorts cast by importance, so the first 12 are the main stars.
    cast = [
        {
            "name": actor["name"],
            "character": actor.get("character"),
            "profile_path": actor.get("profile_path"),
        }
        for actor in credits.get("cast", [])[:max_cast]
    ]

    return {
        "id": details["id"],
        "title": details.get("title", "Unknown title"),
        "tagline": details.get("tagline") or None,   # TMDB sends "" when empty
        "overview": details.get("overview") or None,
        "release_date": details.get("release_date") or None,
        "runtime": details.get("runtime") or None,
        "vote_average": details.get("vote_average"),
        "vote_count": details.get("vote_count"),
        "genres": [genre["name"] for genre in details.get("genres", [])],
        "poster_path": details.get("poster_path"),
        "backdrop_path": details.get("backdrop_path"),
        "directors": directors,
        "cast": cast,
    }
