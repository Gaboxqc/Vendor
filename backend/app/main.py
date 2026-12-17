"""The Vendor web app."""

from fastapi import FastAPI

app = FastAPI(title="Vendor")


@app.get("/api/health")
def health() -> dict[str, str]:
    """Answer if the API is running. The database check comes with tasks 5 and 6."""
    return {"status": "ok"}

_WRONG_TYPE: int = "not a number"
