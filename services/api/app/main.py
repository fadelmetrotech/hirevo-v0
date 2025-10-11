from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Routers
# If you run with: python -m uvicorn services.api.app.main:app ...
# these relative imports are correct.
from .routers import matches
from .routers import entities

app = FastAPI(title="Tiny Matcher API", version="0.1.0")

# CORS (loose for local dev; tighten for prod)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],      # TODO: restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health():
    return {"status": "ok"}

# Mount routers
app.include_router(matches.router, prefix="/matches", tags=["matches"])
app.include_router(entities.router, prefix="/entities", tags=["entities"])

# Optional: quick root hint
@app.get("/")
def root():
    return {"message": "Tiny Matcher API. See /docs"}
