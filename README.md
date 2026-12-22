# CineMatch 🎬🤖

> *"Greetings, human. I am CINE-01. Name a title and I shall analyse it, or let me choose for you."*

Ever spent 40 minutes scrolling for something to watch and then given up and
rewatched the same show again? CINE-01 is a small, slightly dramatic robot
that's here to stop that. Give it a movie, series or anime and it hands you
everything you need to decide. Or answer a few questions and let it pick.

### 👉 [Try it live](https://cine-match-y678.vercel.app/)

![CineMatch home page, with the CINE-01 robot greeting you](docs/screenshots/home.png)

## What CINE-01 can do

- 🔍 **Search anything.** Movies, web series and anime all work. Every result
  leads to a full report: storyline, genre, release date, runtime, cast and
  their roles, director and crew, awards, and what to watch next.
- 🗣️ **Honest reviews.** Real reviews, sorted into good, bad and mixed.
  CINE-01 shows you the bad ones too.
- ⭐ **Your rating counts.** Rate any title from 1 to 10.
- 🎲 **"Help me choose".** Can't decide? Answer a few quick questions and the
  robot does the thinking.

## A quick tour

**Can't decide? Let the robot interview you.** Movie, series, anime, or
"surprise me", then a few more questions.

![The Help me choose questions](docs/screenshots/help-me-choose.png)

**It does the maths.** *"Calculation complete, human. I suggest these 12."*

![A grid of recommended titles](docs/screenshots/results.png)

**Then the full report on any title**, from the tagline right down to the cast.

![The full report for Avatar](docs/screenshots/report.png)

## How it works

```
Website (public/)  →  FastAPI (backend/api.py)  →  TMDB API
HTML, CSS, JavaScript    the backend                  movie data
```

You type in the website. The website asks the backend. The backend asks TMDB,
tidies up the answer, and sends back only what the page needs.

| File | What it does |
|---|---|
| `public/index.html` | The structure of the page |
| `public/style.css` | The look (dark, glowy, sci-fi) |
| `public/app.js` | Decides which page to show |
| `public/report.js` | Draws the report: facts, rating, awards, reviews |
| `public/guide.js` | The "Help me choose" questions |
| `public/helpers.js` | Shared tools: the robot's typing, talking to the API |
| `app.py` | The very first version, made with Streamlit |
| `backend/api.py` | All API routes (see them at `/docs`) |
| `backend/titles.py` | Search, details, reviews and recommendations |
| `backend/awards.py` | Awards from Wikidata |
| `backend/ratings.py` | Saves visitors' ratings in `ratings.db` (SQLite) |
| `backend/tmdb_client.py` | Talks to TMDB and simplifies its answers |
| `backend/models.py` | The shape of the data the API returns |

## Run it on your own computer

1. **Install Python 3.12 or newer.**

2. **Create a virtual environment and install the libraries:**
   ```
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   ```

3. **Get a TMDB token** (it's free). Make an account at themoviedb.org, go to
   Settings → API and copy the **API Read Access Token**. Create a file called
   `.env` in the project folder:
   ```
   TMDB_ACCESS_TOKEN=paste_your_token_here
   ```
   `.env` is in `.gitignore`, so your token never gets uploaded.

4. **Wake up the backend** (terminal 1):
   ```
   .venv\Scripts\python -m uvicorn backend.api:app --reload
   ```
   API docs: http://127.0.0.1:8000/docs

5. **Start the website** (terminal 2):
   ```
   .venv\Scripts\python -m http.server 5500 --directory public
   ```
   Open http://localhost:5500 and say hi to CINE-01.

   The old Streamlit version still works too:
   `.venv\Scripts\python -m streamlit run app.py`

## Things the robot is still learning

- Ratings on the live site are temporary for now and get wiped from time to time.
- Awards come from Wikidata, so some titles are missing a few.
- Some titles barely have any bad reviews.
- You can't search for actors or directors yet.

## Built with

HTML · CSS · JavaScript · Python · FastAPI · Streamlit · httpx · Pydantic · TMDB API

Titles, images and reviews come from [TMDB](https://www.themoviedb.org/).
Awards come from [Wikidata](https://www.wikidata.org/). This product uses the
TMDB API but is not endorsed or certified by TMDB.

*Assembled by robots, for humans.* 🤖
