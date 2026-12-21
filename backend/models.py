
"""
Pydantic models = a description of what our API sends back.

FastAPI uses them to:
  1. check the data has the right shape and types,
  2. drop any extra fields we did not list,
  3. show the exact shape on the /docs page.
"""

from pydantic import BaseModel


class CastMember(BaseModel):
    name: str
    character: str | None = None      # "| None = None" means: may be missing
    profile_path: str | None = None   # photo path; some actors have none


class MovieDetails(BaseModel):
    id: int
    title: str
    tagline: str | None = None
    overview: str | None = None
    release_date: str | None = None
    runtime: int | None = None        # minutes
    vote_average: float | None = None
    vote_count: int | None = None
    genres: list[str] = []
    poster_path: str | None = None
    backdrop_path: str | None = None
    directors: list[str] = []
    cast: list[CastMember] = []
