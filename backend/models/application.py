from datetime import datetime
from sqlalchemy import Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.database import Base

APPLICATION_STATUSES = ["Saved", "Applied", "Interviewing", "Rejected", "Offer"]


class Application(Base):
    __tablename__ = "applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    job_id: Mapped[int] = mapped_column(Integer, ForeignKey("job_listings.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="Saved")
    applied_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    notes: Mapped[str] = mapped_column(Text, nullable=True, default="")

    job: Mapped["JobListing"] = relationship("JobListing", back_populates="applications")  # type: ignore
