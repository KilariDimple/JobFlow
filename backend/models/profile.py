from sqlalchemy import Integer, String, Text, JSON
from sqlalchemy.orm import Mapped, mapped_column
from backend.database import Base


class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=True, default="")
    email: Mapped[str] = mapped_column(String(200), nullable=True, default="")
    phone: Mapped[str] = mapped_column(String(50), nullable=True, default="")
    address: Mapped[str] = mapped_column(String(500), nullable=True, default="")
    work_auth_status: Mapped[str] = mapped_column(String(100), nullable=True, default="")
    github_url: Mapped[str] = mapped_column(String(500), nullable=True, default="")
    linkedin_url: Mapped[str] = mapped_column(String(500), nullable=True, default="")
    portfolio_url: Mapped[str] = mapped_column(String(500), nullable=True, default="")
    pitch: Mapped[str] = mapped_column(Text, nullable=True, default="")
    education_history: Mapped[list] = mapped_column(JSON, nullable=True, default=list)
    work_history: Mapped[list] = mapped_column(JSON, nullable=True, default=list)
    resume_id: Mapped[int] = mapped_column(Integer, nullable=True)
