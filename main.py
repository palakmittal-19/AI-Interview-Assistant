"""
Evaluation Layer — Two clean endpoints.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import uvicorn

from routers import evaluation
from config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 Evaluation Layer starting")
    print(f"   Gemini     : {settings.GEMINI_MODEL}")
    print(f"   Resume API : {settings.RESUME_API_BASE_URL}")
    print(f"   JD API     : {settings.JD_API_BASE_URL}")
    print(f"   Docs       : http://localhost:8011/docs")
    yield
    print("🛑 Evaluation Layer shutting down.")


app = FastAPI(
    title="Evaluation Layer API",
    description="""
## How to use

### Option A — Just evaluate directly
**`POST /api/v1/evaluate`**
Upload resume PDF + paste job details text + paste Q&A transcript → get full evaluation result.

### Option B — Preview first, then evaluate
**Step 1** `POST /api/v1/parse-resume` → upload PDF → verify what was extracted  
**Step 2** `POST /api/v1/evaluate` → upload PDF again + job details + transcript → get result

---

Both endpoints call:
1. **Resume Parser** → extracts candidate info from PDF
2. **JD Module** → generates structured JD from your text
3. **Gemini 2.0 Flash** → cross-checks all three → returns evaluation
    """,
    version="3.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(evaluation.router, prefix="/api/v1", tags=["Evaluation"])


@app.get("/health", tags=["Health"])
async def health():
    return {"status": "ok", "service": "Evaluation Layer", "version": "3.0.0"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8011, reload=True)
