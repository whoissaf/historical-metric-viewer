from sqlalchemy import Column, String, DateTime, Text, Index, JSON, ForeignKey, Enum as SQLEnum
from sqlalchemy import UUID, Integer, Float
from sqlalchemy.orm import declarative_base
from datetime import datetime, timezone
import uuid

Base = declarative_base()

class PainPointDB(Base):
    __tablename__ = "pain_points"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id = Column(String(255), nullable=False)
    source = Column(String(100), nullable=False)
    segment = Column(String(50), nullable=False)  # bottom, middle, elite
    domain = Column(String(50), nullable=False)   # finance, technology, health, etc.
    subdomain = Column(String(100), nullable=True, index=True)
    title = Column(Text, nullable=False)
    body = Column(Text, nullable=False)
    dedup_hash = Column(String(64), nullable=False, index=True)
    llm_status = Column(String(50), nullable=False, default="pending")  # pending, processing, completed, failed
    meta = Column("metadata", JSON, default=dict)
    sentiment_score = Column(Float, nullable=True)
    category = Column(String(100), nullable=True)
    urgency = Column(String(50), nullable=True)
    confidence = Column(Float, nullable=True)
    themes = Column(JSON, default=list)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        Index("ix_pain_points_source_source_id", "source", "source_id", unique=True),
    )

class LLMProcessingJob(Base):
    __tablename__ = "llm_processing_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pain_point_id = Column(UUID(as_uuid=True), ForeignKey("pain_points.id"), nullable=False)
    stage = Column(String(50), nullable=False)  # classify, theme
    prompt_version = Column(String(50), nullable=False)
    input_hash = Column(String(64), nullable=False)
    output_json = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="queued")  # queued, running, completed, failed
    batch_id = Column(UUID(as_uuid=True), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        Index("ix_llm_jobs_pain_point_stage", "pain_point_id", "stage"),
    )

class CrossSegmentPattern(Base):
    __tablename__ = "cross_segment_patterns"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pattern_type = Column(String(100), nullable=False)
    segments = Column(JSON, nullable=False)
    themes = Column(JSON, nullable=False)
    support = Column(Integer, nullable=False)
    confidence = Column(Float, nullable=False)
    lift = Column(Float, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

class HumanitarianDetail(Base):
    __tablename__ = "humanitarian_details"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pain_point_id = Column(UUID(as_uuid=True), ForeignKey("pain_points.id"), nullable=False)
    population_affected = Column(Text, nullable=True)
    severity = Column(String(50), nullable=True)
    location = Column(String(255), nullable=True)
    meta = Column("metadata", JSON, default=dict)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

class AdminAuditLog(Base):
    __tablename__ = "admin_audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    admin_key_hash = Column(String(64), nullable=False)
    action = Column(String(100), nullable=False)
    resource_type = Column(String(100), nullable=True)
    resource_id = Column(UUID(as_uuid=True), nullable=True)
    details = Column(JSON, default=dict)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)