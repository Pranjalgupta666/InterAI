from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..dependencies import get_current_user, deduct_tokens
from ..ai.question_bank import generate_next_question, score_answer, summarize_interview

router = APIRouter(prefix="/interview", tags=["interview"])

MAX_QUESTIONS = 5
COST_PER_QUESTION = 2  # deducted when each answer is scored


@router.post("/start", response_model=schemas.InterviewTurnOut)
def start_interview(
    req: schemas.InterviewStartRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if req.resume_id:
        resume = (
            db.query(models.Resume)
            .filter(models.Resume.id == req.resume_id, models.Resume.user_id == current_user.id)
            .first()
        )
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found.")

    interview = models.Interview(
        user_id=current_user.id,
        resume_id=req.resume_id,
        type=req.type,
        role_target=req.role_target,
        status="in_progress",
        transcript=[],
    )
    db.add(interview)
    db.commit()
    db.refresh(interview)

    first_question = generate_next_question(req.role_target, [], 0)

    transcript = interview.transcript or []
    transcript.append({"question": first_question, "answer": None, "feedback": None})
    interview.transcript = transcript
    db.add(interview)
    db.commit()

    return schemas.InterviewTurnOut(
        interview_id=interview.id, question=first_question, status="in_progress"
    )


@router.post("/answer", response_model=schemas.InterviewTurnOut)
def submit_answer(
    req: schemas.InterviewAnswerRequest,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = (
        db.query(models.Interview)
        .filter(models.Interview.id == req.interview_id, models.Interview.user_id == current_user.id)
        .first()
    )
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    if interview.status == "completed":
        raise HTTPException(status_code=400, detail="This interview is already completed.")

    transcript = interview.transcript or []
    if not transcript or transcript[-1]["answer"] is not None:
        raise HTTPException(status_code=400, detail="No pending question to answer.")

    deduct_tokens(db, current_user, COST_PER_QUESTION, reason=f"{interview.type}_interview_question")

    current_turn = transcript[-1]
    current_turn["answer"] = req.answer
    current_turn["feedback"] = score_answer(current_turn["question"], req.answer)

    asked_questions = [t["question"] for t in transcript]

    if len(transcript) >= MAX_QUESTIONS:
        summary = summarize_interview(transcript)
        interview.status = "completed"
        interview.final_score = summary["final_score"]
        interview.completed_at = datetime.utcnow()
        interview.transcript = transcript
        db.add(interview)
        db.commit()

        return schemas.InterviewTurnOut(
            interview_id=interview.id,
            question=None,
            status="completed",
            turn_feedback=current_turn["feedback"],
            final_score=summary["final_score"],
        )

    next_question = generate_next_question(interview.role_target, asked_questions, len(transcript))
    transcript.append({"question": next_question, "answer": None, "feedback": None})
    interview.transcript = transcript
    db.add(interview)
    db.commit()

    return schemas.InterviewTurnOut(
        interview_id=interview.id,
        question=next_question,
        status="in_progress",
        turn_feedback=current_turn["feedback"],
    )


@router.get("/{interview_id}", response_model=schemas.InterviewOut)
def get_interview(
    interview_id: str,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    interview = (
        db.query(models.Interview)
        .filter(models.Interview.id == interview_id, models.Interview.user_id == current_user.id)
        .first()
    )
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found.")
    return interview


@router.get("", response_model=list[schemas.InterviewOut])
def list_interviews(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(models.Interview)
        .filter(models.Interview.user_id == current_user.id)
        .order_by(models.Interview.created_at.desc())
        .all()
    )
