from datetime import datetime
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr
from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, create_engine
from sqlalchemy.orm import Session, declarative_base, sessionmaker

DATABASE_URL = "sqlite:///./webinars.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class Webinar(Base):
    __tablename__ = "webinars"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    speaker = Column(String, nullable=False)
    topic = Column(String, nullable=False)
    start_at = Column(String, nullable=False)
    meeting_url = Column(String, nullable=False)


class Registration(Base):
    __tablename__ = "registrations"

    id = Column(Integer, primary_key=True, index=True)
    webinar_id = Column(Integer, ForeignKey("webinars.id"), nullable=False)
    full_name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    telegram = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


Base.metadata.create_all(bind=engine)


def seed_initial_data():
    db = SessionLocal()
    try:
        if db.query(Webinar).count() == 0:
            demo = Webinar(
                title="Як запустити молодіжний проєкт з нуля",
                speaker="Команда програми",
                topic="Проєктний менеджмент",
                start_at="2026-12-20 18:00",
                meeting_url="https://meet.google.com/example",
            )
            db.add(demo)
            db.commit()
    finally:
        db.close()


seed_initial_data()

app = FastAPI(title="Youth Webinar MVP")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class WebinarCreate(BaseModel):
    title: str
    speaker: str
    topic: str
    start_at: str
    meeting_url: str


class RegistrationCreate(BaseModel):
    webinar_id: int
    full_name: str
    email: EmailStr
    telegram: str | None = None


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/api/webinars")
def list_webinars(db: Session = Depends(get_db)):
    return db.query(Webinar).all()


@app.post("/api/webinars", status_code=201)
def create_webinar(payload: WebinarCreate, db: Session = Depends(get_db)):
    webinar = Webinar(**payload.model_dump())
    db.add(webinar)
    db.commit()
    db.refresh(webinar)
    return webinar


@app.post("/api/register", status_code=201)
def register_for_webinar(payload: RegistrationCreate, db: Session = Depends(get_db)):
    webinar = db.query(Webinar).filter(Webinar.id == payload.webinar_id).first()
    if not webinar:
        raise HTTPException(status_code=404, detail="Вебінар не знайдено")

    duplicate = (
        db.query(Registration)
        .filter(
            Registration.webinar_id == payload.webinar_id,
            Registration.email == payload.email,
        )
        .first()
    )
    if duplicate:
        raise HTTPException(status_code=400, detail="Ви вже зареєстровані на цей ефір")

    reg = Registration(**payload.model_dump())
    db.add(reg)
    db.commit()
    db.refresh(reg)
    return {
        "id": reg.id,
        "message": "Реєстрацію підтверджено",
        "meeting_url": webinar.meeting_url,
    }


@app.get("/api/registrations")
def list_registrations(db: Session = Depends(get_db)):
    return db.query(Registration).all()
