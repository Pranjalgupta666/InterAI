import os
import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..dependencies import get_current_user, deduct_tokens
from ..utils.resume_parser import extract_text_from_file
from ..utils.pdf_generator import generate_resume_pdf
from ..ai.analyzer import analyze_resume

router = APIRouter(prefix="/resume", tags=["resume"])

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "storage", "uploads")
GENERATED_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "storage", "generated")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(GENERATED_DIR, exist_ok=True)

COST_UPLOAD = 0       # uploading/parsing is free
COST_ANALYZE = 5
COST_GENERATE = 5


@router.post("/upload", response_model=schemas.ResumeOut)
def upload_resume(
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".pdf", ".docx", ".txt"):
        raise HTTPException(status_code=400, detail="Only .pdf, .docx, or .txt files are supported.")

    saved_name = f"{uuid.uuid4()}{ext}"
    saved_path = os.path.join(UPLOAD_DIR, saved_name)
    with open(saved_path, "wb") as f:
        f.write(file.file.read())

    try:
        raw_text = extract_text_from_file(saved_path)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse file: {exc}")

    resume = models.Resume(
        user_id=current_user.id,
        source="uploaded",
        file_path=saved_path,
        raw_text=raw_text,
        parsed_content={"word_count": len(raw_text.split())},
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    return resume


@router.get("/list", response_model=list[schemas.ResumeOut])
def list_resumes(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(models.Resume)
        .filter(models.Resume.user_id == current_user.id)
        .order_by(models.Resume.created_at.desc())
        .all()
    )


@router.post("/analyze", response_model=schemas.ResumeAnalysisOut)
def analyze(
    req: schemas.ResumeAnalyzeRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(models.Resume)
        .filter(models.Resume.id == req.resume_id, models.Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    deduct_tokens(db, current_user, COST_ANALYZE, reason="resume_analysis")

    result = analyze_resume(resume.raw_text or "", req.job_description)

    analysis = models.ResumeAnalysis(
        resume_id=resume.id,
        job_description=req.job_description,
        ats_score=result["ats_score"],
        feedback=result,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    return analysis


@router.post("/generate")
def generate(
    req: schemas.ResumeGenerateRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    deduct_tokens(db, current_user, COST_GENERATE, reason="resume_generation")

    filename = f"{uuid.uuid4()}.pdf"
    output_path = os.path.join(GENERATED_DIR, filename)
    generate_resume_pdf(output_path, req.model_dump())

    resume = models.Resume(
        user_id=current_user.id,
        source="generated",
        file_path=output_path,
        raw_text=None,
        parsed_content=req.model_dump(),
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    return {"resume_id": resume.id, "download_url": f"/resume/download/{resume.id}"}


@router.get("/download/{resume_id}")
def download(
    resume_id: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(models.Resume)
        .filter(models.Resume.id == resume_id, models.Resume.user_id == current_user.id)
        .first()
    )
    if not resume or not resume.file_path or not os.path.exists(resume.file_path):
        raise HTTPException(status_code=404, detail="File not found.")
    return FileResponse(resume.file_path, filename="resume.pdf", media_type="application/pdf")
