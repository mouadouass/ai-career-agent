import re
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

from backend.agent.tools import analyze_cv
from backend.api.schemas.candidate import CandidateProfile

UPLOAD_DIR = Path("data/uploads")
MAX_SIZE = 5 * 1024 * 1024  # 5 Mo

router = APIRouter(prefix="/cv", tags=["cv"])


class CVAnalysis(BaseModel):
    cv_id: str
    profile: CandidateProfile


def cv_path(cv_id: str) -> Path:
    """Valide l'identifiant (anti path traversal) et retourne le chemin du CV."""
    if not re.fullmatch(r"[0-9a-f]{32}", cv_id):
        raise HTTPException(status_code=400, detail="cv_id invalide.")
    path = UPLOAD_DIR / f"{cv_id}.pdf"
    if not path.exists():
        raise HTTPException(status_code=404, detail="CV introuvable. Importe-le d'abord.")
    return path


@router.post("/analyze", response_model=CVAnalysis)
def analyze(file: UploadFile = File(...)):
    content = file.file.read(MAX_SIZE + 1)
    if len(content) > MAX_SIZE:
        raise HTTPException(status_code=413, detail="Fichier trop volumineux (5 Mo max).")
    if not content.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="Le fichier doit être un PDF.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    cv_id = uuid.uuid4().hex
    path = UPLOAD_DIR / f"{cv_id}.pdf"
    path.write_bytes(content)

    try:
        profile = analyze_cv(str(path))
    except Exception as e:
        path.unlink(missing_ok=True)
        raise HTTPException(status_code=422, detail=f"Impossible d'analyser le CV : {e}")
    return CVAnalysis(cv_id=cv_id, profile=profile)