
import logging

import httpx
from fastapi import FastAPI, HTTPException

from backend.models import MovieDetails
from backend.tmdb_client import search_movies, get_movie_details, simplify_movie

# A logger prints messages with a level (INFO, WARNING, ERROR) and a timestamp.
# It replaces the print() debugging we had before.
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("cinematch")

app = FastAPI(title="CineMatch API")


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
def home():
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
