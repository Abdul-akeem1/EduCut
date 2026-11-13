from fastapi import FastAPI

app = FastAPI(title="EduCut API")


@app.get("/api/health")
def health() -> dict[str, str]:
    """Used by the frontend to check the backend is running."""
    return {"status": "ok"}
