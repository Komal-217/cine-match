# CineMatch 🎬

A website about movies, series and anime, presented by a robot called CINE-01.

- **Search** a title and get a full report: storyline, genre, release date,
  cast and roles, director and crew, awards, and what to watch next
- **Honest reviews**, sorted into good, bad and mixed
- **Rate** any title yourself
- **Help me choose**: answer a few questions and get recommendations

Titles, images and reviews come from [TMDB](https://www.themoviedb.org/).
Awards come from [Wikidata](https://www.wikidata.org/).

## How it works

```
Website (frontend/)  →  FastAPI (backend/api.py)  →  TMDB API
HTML, CSS, JavaScript    the backend                  movie data
```

| File | What it does |
|---|---|
| `frontend/index.html` | The structure of the page |
| `frontend/style.css` | The look |
| `frontend/app.js` | Decides which page to show |
| `frontend/report.js` | Draws the report: facts, rating, awards, reviews |
| `frontend/guide.js` | The "Help me choose" questions |
| `frontend/helpers.js` | Shared tools: typing effect, talking to the API |
| `app.py` | The first version of the website, made with Streamlit |
| `backend/api.py` | All API routes (see them at `/docs`) |
| `backend/titles.py` | Search, details, reviews and recommendations |
| `backend/awards.py` | Awards from Wikidata |
| `backend/ratings.py` | Saves visitors' ratings in `ratings.db` (SQLite) |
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
   python -m http.server 5500 --directory frontend
   ```
   Open http://localhost:5500

   The older Streamlit version still works too: `streamlit run app.py`

## Built with

HTML · CSS · JavaScript · Python · FastAPI · Streamlit · httpx · Pydantic · TMDB API
