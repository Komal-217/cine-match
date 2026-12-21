
import streamlit as st
import httpx

# ----------------------------------
# 1. BACKEND CONNECTION
# ----------------------------------

API_URL = "http://127.0.0.1:8000"

# How long the website waits for our backend. It must be LONGER than the
# backend's worst case with retries (about 38s, see backend/tmdb_client.py),
# so the backend can always reply with a clear error first.
API_TIMEOUT = 45.0


# ----------------------------------
# 2. PAGE CONFIGURATION
# ----------------------------------

st.set_page_config(
    page_title="CineMatch | Movie Intelligence",
    page_icon="🤖",
    layout="wide"
)

# Remember search results and selected movie

if "search_results" not in st.session_state:
    st.session_state.search_results = []

if "selected_movie_id" not in st.session_state:
    st.session_state.selected_movie_id = None

if "selected_movie_title" not in st.session_state:
    st.session_state.selected_movie_title = ""


# ----------------------------------
# HELPERS
# ----------------------------------

TMDB_IMAGE_URL = "https://image.tmdb.org/t/p"


def tmdb_image(path, size="w500"):
    """
    TMDB only gives a file path like "/abc.jpg".
    The full URL is: base + size + path. Sizes: w185 (small), w500, w1280 (large).
    """
    if not path:
        return None
    return f"{TMDB_IMAGE_URL}/{size}{path}"


def format_runtime(minutes):
    """169 -> '2h 49m'. divmod gives (whole hours, leftover minutes)."""
    if not minutes:
        return "Not available"
    hours, mins = divmod(minutes, 60)
    return f"{hours}h {mins}m"


# @st.cache_data remembers the answer for each input.
# Streamlit reruns this whole script on every click, so without caching
# we would ask the backend (and TMDB) again and again for the same thing.
# ttl=3600 means "forget the answer after 1 hour". Errors are never cached.

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_search(query):
    response = httpx.get(f"{API_URL}/search", params={"query": query}, timeout=API_TIMEOUT)
    response.raise_for_status()
    return response.json()


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_movie(movie_id):
    response = httpx.get(f"{API_URL}/movie/{movie_id}", timeout=API_TIMEOUT)
    response.raise_for_status()
    return response.json()


# ----------------------------------
# 3. FUTURISTIC DESIGN
# ----------------------------------

st.markdown("""
<style>

/* Main background */
.stApp {
    background:
        radial-gradient(circle at 50% 0%, #17283a 0%, #0b111b 45%, #070b12 100%);
    color: #e5edf5;
}

/* Main content width */
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* Main title */
.main-title {
    text-align: center;
    font-size: 48px;
    font-weight: 800;
    letter-spacing: 5px;
    color: #d9f1ff;
    text-shadow: 0 0 12px rgba(130, 205, 235, 0.35);
}

/* Subtitle */
.subtitle {
    text-align: center;
    color: #9aafc2;
    font-size: 16px;
    letter-spacing: 2px;
}

/* Robot message */
.robot-message {
    background: rgba(23, 40, 57, 0.65);
    border: 1px solid #31485b;
    border-radius: 12px;
    padding: 18px;
    color: #b9ddec;
    text-align: center;
    margin-top: 25px;
    margin-bottom: 25px;
}

/* Section headings */
h2, h3 {
    color: #ccecff !important;
    text-shadow: 0 0 8px rgba(130, 205, 235, 0.2);
}

/* Search input */
.stTextInput input {
    background-color: #111d2a;
    color: #e5edf5;
    border: 1px solid #48647a;
    border-radius: 10px;
}

/* Search button */
.stButton button {
    background: linear-gradient(135deg, #294b63, #183044);
    color: white;
    border: 1px solid #6b9bb5;
    border-radius: 9px;
    padding: 8px 28px;
    transition: 0.3s;
}

.stButton button:hover {
    border-color: #b9eaff;
    color: #d9f1ff;
    box-shadow: 0 0 12px rgba(130, 205, 235, 0.25);
}

/* Movie cards */
.movie-card {
    background: rgba(19, 31, 45, 0.8);
    border: 1px solid #2d4052;
    border-radius: 12px;
    padding: 16px;
    margin-bottom: 12px;
}

hr {
    border-color: #2b3d4e;
}

/* ---- Movie report ---- */

.report-title {
    font-size: 38px;
    font-weight: 800;
    letter-spacing: 1px;
    color: #d9f1ff;
    text-shadow: 0 0 10px rgba(130, 205, 235, 0.3);
}

.tagline {
    font-style: italic;
    color: #8fb8cc;
    margin-bottom: 18px;
}

/* Big numbers from st.metric */
[data-testid="stMetricValue"] {
    color: #d9f1ff;
    font-size: 24px;
}

/* Rounded corners on every image (posters, backdrop, cast photos) */
[data-testid="stImage"] img {
    border-radius: 10px;
}

/* Cast cards */
.cast-name {
    font-weight: 700;
    color: #e5edf5;
    margin-top: 6px;
    line-height: 1.2;
}

.cast-character {
    font-size: 13px;
    color: #8aa3b8;
    line-height: 1.2;
}

/* Placeholder when an actor has no photo */
.no-photo {
    aspect-ratio: 2 / 3;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 48px;
    background: #111d2a;
    border: 1px solid #2d4052;
    border-radius: 10px;
}

</style>
""", unsafe_allow_html=True)


# ----------------------------------
# 4. HOMEPAGE
# ----------------------------------

st.markdown(
    '<div class="main-title">CINEMATCH</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="subtitle">MOVIE INTELLIGENCE SYSTEM · VERSION 1.0</div>',
    unsafe_allow_html=True
)

st.markdown("""
<div class="robot-message">
    <b>[ CINE-01 SYSTEM ONLINE ]</b><br><br>
    Greetings, human. I am CINE-01, your personal movie intelligence assistant.<br>
    Tell me what you wish to watch. I shall analyse the cinematic database.
</div>
""", unsafe_allow_html=True)


# ----------------------------------
# 5. MOVIE SEARCH
# ----------------------------------

st.header("⌕  Discover Your Next Movie")

movie = st.text_input(
    "Enter a movie name",
    placeholder="e.g. Interstellar, Inception, The Dark Knight..."
)

search_clicked = st.button("INITIALIZE SEARCH")



# ----------------------------------
# 6. CONNECT TO FASTAPI
# ----------------------------------

if search_clicked:

    # Clear the previously selected movie when starting a new search
    st.session_state.selected_movie_id = None
    st.session_state.selected_movie_title = ""

    if not movie.strip():
        st.warning("[ INPUT REQUIRED ] Please enter a movie name.")

    else:
        with st.spinner("[ CINE-01 ] Scanning the cinematic database..."):

            try:
                data = fetch_search(movie.strip())

                st.session_state.search_results = data.get("results", [])

                if not st.session_state.search_results:
                    st.info(
                        "[ NO MATCH FOUND ] Try another movie title, human."
                    )

            except httpx.TimeoutException as error:

                st.error("[ TIMEOUT ERROR ] The request took too long.")

                st.code(repr(error))

                st.session_state.search_results = []


            except httpx.ConnectError as error:

                st.error("[ CONNECTION ERROR ] Could not reach FastAPI.")

                st.code(repr(error))

                st.session_state.search_results = []


            except httpx.HTTPStatusError as error:

                st.error(
                f"[ API ERROR ] FastAPI returned status {error.response.status_code}"
            )

                st.code(error.response.text)

                st.session_state.search_results = []


            except httpx.HTTPError as error:

                st.error("[ HTTPX ERROR ]")

                st.code(repr(error))

                st.session_state.search_results = []

# DISPLAY SAVED SEARCH RESULTS
# This section runs even when search_clicked is False.
# It is hidden while a movie report is open.

if st.session_state.search_results and st.session_state.selected_movie_id is None:

    results = st.session_state.search_results

    st.success(
        f"[ ANALYSIS COMPLETE ] Found {len(results)} matching movies."
    )

    st.markdown("## 🎬 Search Results")

    for item in results:

        st.divider()

        col1, col2 = st.columns([1, 3])

        with col1:

            poster_url = tmdb_image(item.get("poster_path"))

            if poster_url:
                st.image(poster_url, width=190)

            else:
                st.write("Poster unavailable")

        with col2:

            st.subheader(
                item.get("title", "Unknown title")
            )

            release_date = (
                item.get("release_date")
                or "Not available"
            )

            rating = item.get("vote_average")

            st.write("📅 Release date:", release_date)

            if rating is not None:
                st.write(f"⭐ Rating: {rating}/10")
            else:
                st.write("⭐ Rating: Not available")

            st.write(
                item.get("overview")
                or "No description available."
            )

            if st.button(
                "VIEW FULL REPORT",
                key=f"details_{item.get('id')}"
            ):

                st.session_state.selected_movie_id = item.get("id")

                st.session_state.selected_movie_title = (
                    item.get("title", "Selected movie")
                )

                # Start the script again right away, so the results list
                # disappears and the report is drawn in its place.
                st.rerun()


# ----------------------------------
# 7. FETCH SELECTED MOVIE DETAILS
# ----------------------------------

movie_details = None

if st.session_state.selected_movie_id is not None:

    movie_id = st.session_state.selected_movie_id

    # Back button: forget the selected movie and redraw the page.
    # The search results are still saved in session_state, so they come back.
    if st.button("← BACK TO RESULTS"):
        st.session_state.selected_movie_id = None
        st.session_state.selected_movie_title = ""
        st.rerun()

    st.header("🤖 CINE-01 MOVIE INTELLIGENCE REPORT")

    with st.spinner(
        f"[ CINE-01 ] Analysing {st.session_state.selected_movie_title}..."
    ):

        try:
            movie_details = fetch_movie(movie_id)

        except httpx.HTTPStatusError as error:
            # Our FastAPI backend puts a readable message in "detail".
            try:
                message = error.response.json().get("detail", "Unknown error")
            except ValueError:
                message = error.response.text
            st.error(f"[ API ERROR {error.response.status_code} ] {message}")

        except httpx.ConnectError:
            st.error("[ CONNECTION ERROR ] Could not reach FastAPI. Is it running?")

        except httpx.HTTPError as error:
            st.error(f"[ ERROR ] {type(error).__name__}")


# ----------------------------------
# 8. DISPLAY MOVIE INFORMATION
# ----------------------------------

if movie_details:

    # --- 8a. Backdrop: the wide image from the film ---
    backdrop_url = tmdb_image(movie_details.get("backdrop_path"), "w1280")
    if backdrop_url:
        st.image(backdrop_url, width="stretch")

    # --- 8b. Poster + key facts side by side ---
    col1, col2 = st.columns([1, 3], gap="large")

    with col1:
        poster_url = tmdb_image(movie_details.get("poster_path"))
        if poster_url:
            st.image(poster_url, width="stretch")
        else:
            st.write("Poster unavailable")

    with col2:
        st.markdown(
            f'<div class="report-title">{movie_details["title"]}</div>',
            unsafe_allow_html=True
        )

        tagline = movie_details.get("tagline")
        if tagline:
            st.markdown(
                f'<div class="tagline">“{tagline}”</div>',
                unsafe_allow_html=True
            )

        # st.metric shows a big number with a small label: good for key facts.
        m1, m2, m3 = st.columns(3)

        rating = movie_details.get("vote_average")
        votes = movie_details.get("vote_count") or 0
        m1.metric(
            "⭐ Rating",
            f"{rating:.1f}/10" if rating else "N/A",
            help=f"Based on {votes:,} TMDB votes"
        )
        m2.metric("⏱ Runtime", format_runtime(movie_details.get("runtime")))
        m3.metric(
            "📅 Released",
            movie_details.get("release_date") or "N/A"
        )

        directors = movie_details.get("directors", [])
        genres = movie_details.get("genres", [])

        st.write("🎬 **Director:**", ", ".join(directors) or "Not available")
        st.write("🎭 **Genres:**", ", ".join(genres) or "Not available")

        # --- 8c. The detailed description ---
        st.markdown("### 📖 Storyline")
        st.write(movie_details.get("overview") or "No storyline available.")

    # --- 8d. Cast grid ---
    cast = movie_details.get("cast", [])

    if cast:
        st.markdown("### 👥 Top Cast")

        per_row = 6

        # Walk through the cast 6 at a time: cast[0:6], cast[6:12], ...
        for start in range(0, len(cast), per_row):

            row = cast[start:start + per_row]
            columns = st.columns(per_row)

            # zip pairs each actor with a column. If the last row has fewer
            # than 6 actors, zip simply stops early.
            for column, actor in zip(columns, row):
                with column:
                    photo_url = tmdb_image(actor.get("profile_path"), "w185")

                    if photo_url:
                        st.image(photo_url, width="stretch")
                    else:
                        st.markdown(
                            '<div class="no-photo">👤</div>',
                            unsafe_allow_html=True
                        )

                    st.markdown(
                        f'<div class="cast-name">{actor["name"]}</div>'
                        f'<div class="cast-character">'
                        f'{actor.get("character") or ""}</div>',
                        unsafe_allow_html=True
                    )
    else:
        st.info("[ NO CAST DATA ] Cast information is not available.")


# ----------------------------------
# 9. FOOTER
# ----------------------------------

st.divider()

st.markdown("""
<div style="text-align:center; color:#71869a; padding:15px;">
    CINE-01 © CINEMATCH<br>
    <small>[ DESIGNED TO EXPLORE THE CINEMATIC UNIVERSE ]</small>
</div>
""", unsafe_allow_html=True)
