from fastapi import FastAPI
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from backend.api.routes import agent, cv, jobs

app = FastAPI(title="AI Career Agent", version="0.1.0")

app.include_router(cv.router)
app.include_router(jobs.router)
app.include_router(agent.router)


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok"}

@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/app/")


app.mount("/app", StaticFiles(directory="web", html=True, check_dir=False), name="web")