
from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates

app = FastAPI()

templates = Jinja2Templates(directory="backend/templates")
 
@app.get("/")
def home(request: Request):

    movies = [
        {
            "title": "Interstellar",
            "year": 2014,
            "genre": "Sci-Fi",
            "rating": 8.7
        },
        {
            "title": "Inception",
            "year": 2010,
            "genre": "Sci-Fi",
            "rating": 8.8
        },
        {
            "title": "The Dark Knight",
            "year": 2008,
            "genre": "Action",
            "rating": 9.0
        }
    ]

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "username": "Komal",
            "movies": movies
        }
    )

        
    