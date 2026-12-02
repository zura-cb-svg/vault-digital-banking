from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.routers.auth import router as auth_router
from app.routers.accounts import router as accounts_router
from app.routers.transfers import router as transfer_router

app = FastAPI(title="VAULT Digital Banking", version="1.0.0",
              description="Educational banking simulator. Virtual funds only.")
app.include_router(auth_router)
app.include_router(accounts_router)
app.include_router(transfer_router)

@app.get("/health", tags=["System"])
def health():
    return {"status": "ok"}

web = Path(__file__).resolve().parent / "web"
app.mount("/assets", StaticFiles(directory=web), name="assets")

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(web / "index.html")
