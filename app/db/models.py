from sqlalchemy import Column, String, DateTime, Text, Index, JSON, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import declarative_base
from datetime import datetime
import uuid

Base = declarative_base()

class PainPointDB(Base):
    __tablename__ = "pain_points"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id = Column(String(255), nullable=False)
    source = Column(String(100), nullable=False)
    segment = Column(String(50), nullable=False)  # bottom, middle, elite
    domain = Column(String(50), nullable=False)   # finance, technology, health, etc.
    subdomain = Column(String(100), nullable=True, index=True)
    title = Column(Text, nullable=False)
    body = Column(Text, nullable=False)
    dedup_hash = Column(String(64), nullable=False, unique=True, index=True)
    llm_status = Column(String(50), nullable=False, default="pending")  # pending, processing, completed, failed
    meta = Column("metadata", JSON, default=dict)
    sentiment_score = Column(Text, nullable=True)
    category = Column(String(100), nullable=True)
    urgency = Column(String(50), nullable=True)
    confidence = Column(Text, nullable=True)
    themes = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_pain_points_source_source_id", "source", "source_id", unique=True),
    )

class LLMProcessingJob(Base):
    __tablename__ = "llm_processing_jobs"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pain_point_id = Column(PGUUID(as_uuid=True), ForeignKey("pain_points.id"), nullable=False)
    stage = Column(String(50), nullable=False)  # classify, theme
    prompt_version = Column(String(50), nullable=False)
    input_hash = Column(String(64), nullable=False)
    output_json = Column(JSON, nullable=True)
    error = Column(Text, nullable=True)
    status = Column(String(50), nullable=False, default="queued")  # queued, running, completed, failed
    batch_id = Column(PGUUID(as_uuid=True), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_llm_jobs_pain_point_stage", "pain_point_id", "stage"),
    )

class CrossSegmentPattern(Base):
    __tablename__ = "cross_segment_patterns"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pattern_type = Column(String(100), nullable=False)
    segments = Column(JSON, nullable=False)
    themes = Column(JSON, nullable=False)
    support = Column(Text, nullable=False)
    confidence = Column(Text, nullable=False)
    lift = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

class HumanitarianDetail(Base):
    __tablename__ = "humanitarian_details"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    pain_point_id = Column(PGUUID(as_uuid=True), ForeignKey("pain_points.id"), nullable=False)
    population_affected = Column(Text, nullable=True)
    severity = Column(String(50), nullable=True)
    location = Column(String(255), nullable=True)
    meta = Column("metadata", JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

class AdminAuditLog(Base):
    __tablename__ = "admin_audit_logs"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    admin_key_hash = Column(String(64), nullable=False)
    action = Column(String(100), nullable=False)
    resource_type = Column(String(100), nullable=True)
    resource_id = Column(PGUUID(as_uuid=True), nullable=True)
    details = Column(JSON, default=dict)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)