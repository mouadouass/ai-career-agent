import hashlib
from pathlib import Path

from backend.api.schemas.candidate import CandidateProfile
from backend.database.connection import SessionLocal, engine
from backend.database.models import Base, ProfileRecord
from backend.services.build_profile import build_profile

Base.metadata.create_all(engine)

EXTRACTOR_VERSION = "v2"  # à incrémenter à chaque changement de l'extraction


def file_hash(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest() + "-" + EXTRACTOR_VERSION


def get_or_build_profile(pdf_path: str) -> tuple[CandidateProfile, bool]:
    """Retourne (profil, venait_du_cache)."""
    h = file_hash(pdf_path)
    with SessionLocal() as session:
        record = session.query(ProfileRecord).filter_by(cv_hash=h).first()
        if record:
            return CandidateProfile.model_validate_json(record.profile_json), True

        profile = build_profile(pdf_path)
        session.add(
            ProfileRecord(
                cv_hash=h,
                name=profile.name,
                profile_json=profile.model_dump_json(),
            )
        )
        session.commit()
        return profile, False


if __name__ == "__main__":
    import time

    start = time.time()
    profile, cached = get_or_build_profile("data/cvs/cv_test.pdf")
    print(f"Depuis le cache : {cached} | Durée : {time.time() - start:.1f} s")
    print(profile.name, "-", len(profile.technical_skills), "compétences")