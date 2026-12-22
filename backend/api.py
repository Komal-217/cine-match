
import logging
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from backend import awards, ratings, titles
from backend.models import MovieDetails, NewRating
from backend.tmdb_client import search_movies, get_movie_details, simplify_movie

# A logger prints messages with a level (INFO, WARNING, ERROR) and a timestamp.
# It replaces the print() debugging we had before.
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("cinematch")

app = FastAPI(title="CineMatch API")

# CORS: browsers block a page from reading data from a different address
# unless that address allows it. Our page is on port 5500 and this API is on
# port 8000, so we allow the page here. (Streamlit never needed this, because
# there Python makes the request, not the browser.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5500", "http://127.0.0.1:5500"],
    allow_methods=["GET", "PUT"],
    allow_headers=["Content-Type"],
)


def call_tmdb(tmdb_function, *args):
    """
    Run a function that talks to TMDB and turn its errors into
    clear HTTP errors for our frontend.

    tmdb_client uses httpx, so these are the errors that can really happen:
      - httpx.HTTPStatusError -> TMDB answered, but with an error code (404, 401...)
      - httpx.RequestError    -> we never got an answer (no internet, timeout...)
      - ValueError            -> our own check: the TMDB token is missing
    """
    try:
        return tmdb_function(*args)

    except httpx.HTTPStatusError as error:
        status = error.response.status_code
        logger.warning("TMDB returned status %s for %s", status, error.request.url)

        if status == 404:
            raise HTTPException(status_code=404, detail="Movie not found.")

        raise HTTPException(status_code=502, detail="TMDB returned an error.")

    except httpx.RequestError as error:
        logger.error("Could not reach TMDB: %r", error)
        raise HTTPException(status_code=503, detail="Unable to connect to TMDB.")

    except ValueError:
        raise HTTPException(status_code=500, detail="TMDB access token is missing.")


@app.get("/")
def home(request: Request):
    # Online (Vercel), the main address should show the website itself.
    # Vercel serves the files in public/ for us, so we send visitors there.
    # On your computer (localhost) the website runs separately on port 5500.
    if request.url.hostname not in ("127.0.0.1", "localhost"):
        return RedirectResponse("/index.html")
    return {
        "message": "Welcome to CineMatch API!",
        "status": "Running"
    }


@app.get("/search")
def search(query: str):

    if not query.strip():
        raise HTTPException(status_code=400, detail="Please enter a movie name.")

    logger.info("Searching TMDB for %r", query)
    return call_tmdb(search_movies, query)


# response_model tells FastAPI: "the answer must look like MovieDetails".
@app.get("/movie/{movie_id}", response_model=MovieDetails)
def movie_details(movie_id: int):

    logger.info("Fetching details for movie %s", movie_id)
    raw = call_tmdb(get_movie_details, movie_id)   # big TMDB answer
    return simplify_movie(raw)                     # small, clean answer


# ---------- Movies, series and anime (used by the website in public/) ----------
# The two routes above are kept for the older Streamlit version.

# Literal = only these exact words are allowed. Anything else gets a 422 error.
Kind = Literal["movie", "tv"]


@app.get("/titles")
def search_titles(query: str):
    if not query.strip():
        raise HTTPException(status_code=400, detail="Please enter a title.")
    return call_tmdb(titles.search_titles, query.strip())


@app.get("/titles/{kind}/{title_id}")
def title_details(kind: Kind, title_id: int):
    return call_tmdb(titles.get_title, kind, title_id)


@app.get("/titles/{kind}/{title_id}/reviews")
def title_reviews(kind: Kind, title_id: int):
    return call_tmdb(titles.get_reviews, kind, title_id)


@app.get("/titles/{kind}/{title_id}/rating")
def read_rating(kind: Kind, title_id: int, visitor: str):
    return ratings.read_rating(visitor, kind, title_id)


# PUT = "store this". Doing it twice gives the same result as doing it once.
@app.put("/titles/{kind}/{title_id}/rating")
def save_rating(kind: Kind, title_id: int, rating: NewRating):
    ratings.save_rating(rating.visitor, kind, title_id, rating.score)
    return ratings.read_rating(rating.visitor, kind, title_id)


@app.get("/awards/{wikidata_id}")
def title_awards(wikidata_id: str):
    try:
        return awards.get_awards(wikidata_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="That is not a Wikidata id.")
    except httpx.HTTPError as error:
        logger.warning("Wikidata problem: %r", error)
        raise HTTPException(status_code=503, detail="Unable to load awards right now.")


@app.get("/recommend")
def recommend(
    want: Literal["movie", "tv", "anime", "any"] = "any",
    genres: str = "",   # e.g. "comedy,romance"
    era: Literal["any", "new", "2000s", "classic"] = "any",
    language: Literal["any", "en", "hi", "ko", "ja", "es", "fr"] = "any",
    fame: Literal["popular", "hidden"] = "popular",
):
    chosen = [genre for genre in genres.split(",") if genre]
    if len(chosen) > 3 or any(genre not in titles.GENRES for genre in chosen):
        raise HTTPException(status_code=400, detail="Choose up to three genres from the list.")
    return call_tmdb(titles.recommend, want, chosen, era, language, fame)
