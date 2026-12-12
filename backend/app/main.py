from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import auth, tokens, resume, interview

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AI Interviewer API",
    description="Sem project backend - auth, JWT, AI chat/video interviews, "
                 "resume generator/analyzer, and a token system. Built entirely "
                 "with free/open-source libraries - no paid AI API required.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5500"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(auth.router)
app.include_router(tokens.router)
app.include_router(resume.router)
app.include_router(interview.router)


@app.get("/")
def root():
    return {"message": "AI Interviewer API is running. See /docs for API docs."}


@app.get("/health")
def health():
    return {"status": "ok"}
