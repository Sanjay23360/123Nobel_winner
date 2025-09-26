
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import httpx

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Jinja2 setup
templates = Jinja2Templates(directory="templates")

BASE_URL = "https://api.nobelprize.org/2.0"


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "results": None})


@app.post("/search", response_class=HTMLResponse)
async def search(
    request: Request,
    year: str = Form(None),
    name: str = Form(None),
    category: str = Form(None)
):
    results = []

    try:
        async with httpx.AsyncClient() as client:
            url = None

            # Search by year + optional category
            if year:
                if category and category != "all":
                    url = f"{BASE_URL}/nobelPrizes?nobelPrizeYear={year}&nobelPrizeCategory={category}"
                else:
                    url = f"{BASE_URL}/nobelPrizes?nobelPrizeYear={year}"

            # Search by name
            elif name:
                url = f"{BASE_URL}/laureates?name={name}"

            if url:
                response = await client.get(url)
                response.raise_for_status()
                data = response.json()

                # Case 1: Year search
                if "nobelPrizes" in data:
                    for prize in data["nobelPrizes"]:
                        for laureate in prize.get("laureates", []):
                            results.append({
                                "year": prize["awardYear"],
                                "category": prize["category"]["en"],
                                "name": laureate["knownName"]["en"]
                                    if laureate.get("knownName") else "Unknown",
                                "motivation": laureate.get("motivation", {}).get("en", "No info"),
                                "image": laureate.get("portrait", {}).get("url")  # Nobel API provides portrait images
                            })

                # Case 2: Name search
                elif "laureates" in data:
                    for person in data["laureates"]:
                        prizes = person.get("nobelPrizes", [])
                        for prize in prizes:
                            results.append({
                                "year": prize["awardYear"],
                                "category": prize["category"]["en"],
                                "name": person["knownName"]["en"]
                                    if person.get("knownName") else "Unknown",
                                "motivation": prize.get("motivation", {}).get("en", "No info"),
                                "image": person.get("portrait", {}).get("url")
                            })

    except httpx.HTTPError as e:
        raise HTTPException(status_code=500, detail=f"Error fetching Nobel data: {str(e)}")

    return templates.TemplateResponse("index.html", {"request": request, "results": results})







# ✅ Auto-run server when you run `python main.py`
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)






