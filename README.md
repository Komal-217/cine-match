# CineMatch 🎬

A movie search website. Search any film and get a full report: storyline,
tagline, rating, runtime, director, genres and the top cast with photos.

Movie data comes from [TMDB](https://www.themoviedb.org/).

## How it works

```
Browser  →  Streamlit (app.py)  →  FastAPI (backend/api.py)  →  TMDB API
             the frontend           the backend                 movie data
```

| File | What it does |
|---|---|
| `app.py` | The website you see (Streamlit) |
| `backend/api.py` | API routes: `/search` and `/movie/{id}` |
| `backend/tmdb_client.py` | Talks to TMDB and simplifies its answers |
| `backend/models.py` | The shape of the data the API returns |

## Run it on your computer

1. **Install Python 3.12 or newer.**

2. **Create a virtual environment and install the libraries:**
   ```
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. **Get a TMDB token.** Make a free account at themoviedb.org. Then go to
   Settings → API and copy the **API Read Access Token**. Create a file
   called `.env` in the project folder:
   ```
   TMDB_ACCESS_TOKEN=paste_your_token_here
   ```
   `.env` is listed in `.gitignore`, so your token never gets uploaded.

4. **Start the backend** (terminal 1):
   ```
   uvicorn backend.api:app --reload
   ```
   API docs: http://127.0.0.1:8000/docs

5. **Start the website** (terminal 2):
   ```
   streamlit run app.py
   ```
   It opens at http://localhost:8501

## Built with

Python · Streamlit · FastAPI · httpx · Pydantic · TMDB API

## Next

A hand-built HTML/CSS/JavaScript frontend in `frontend/`.
