
from backend.tmdb_client import search_movies

# Search for Interstellar
data = search_movies("Interstellar")

# Print the movie results
for movie in data["results"][:5]:
    print("Title:", movie["title"])
    print("Release Date:", movie["release_date"])
    print("Rating:", movie["vote_average"])
    print("----------------------")
