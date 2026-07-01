from datetime import datetime
from sqlalchemy import Integer, String, Text, DateTime, Boolean, JSON, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.database import Base


class JobListing(Base):
    __tablename__ = "job_listings"
    __table_args__ = (UniqueConstraint("apply_url", name="uq_job_apply_url"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    source_platform: Mapped[str] = mapped_column(String(50), nullable=False)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    company: Mapped[str] = mapped_column(String(200), nullable=False)
    location: Mapped[str] = mapped_column(String(300), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    apply_url: Mapped[str] = mapped_column(String(2000), nullable=False, unique=True)
    experience_level: Mapped[str] = mapped_column(String(50), nullable=True)
    field_tags: Mapped[list] = mapped_column(JSON, nullable=True, default=list)
    remote: Mapped[bool] = mapped_column(Boolean, default=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    applications: Mapped[list] = relationship("Application", back_populates="job", lazy="select")
