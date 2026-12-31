"""Modèles de données pour Miroir de Code"""
from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class AgentType(str, Enum):
    CLAUDE_CODE = "claude-code"
    CODEX = "codex"
    GEMINI = "gemini"
    CUSTOM = "custom"


class CommitData(BaseModel):
    """Données d'un commit extraites de git log"""
    hash: str
    short_hash: str
    author: str
    author_email: str
    date: datetime
    message: str
    subject: str  # première ligne du message
    body: str     # reste du message
    files_changed: int
    insertions: int
    deletions: int
    file_names: list[str] = Field(default_factory=list)


class GitStats(BaseModel):
    """Statistiques globales du repo"""
    total_commits: int
    commits_analyzed: int
    date_range: tuple[datetime, datetime]
    unique_authors: int
    total_insertions: int
    total_deletions: int
    total_files_changed: int


class DimensionScore(BaseModel):
    """Score sur une dimension du profil"""
    name: str
    key: str
    score: float  # 0-100
    interpretation: str
    raw_value: Optional[float] = None

    @field_validator("score")
    @classmethod
    def _limiter(cls, value: float) -> float:
        return min(100.0, max(0.0, value))


class DeveloperProfile(BaseModel):
    """Profil développeur complet"""
    nickname: str
    tagline: str
    dimensions: list[DimensionScore]
    top_languages: list[tuple[str, int]] = Field(default_factory=list)
    top_file_patterns: list[tuple[str, int]] = Field(default_factory=list)
    commit_frequency: dict[str, int] = Field(default_factory=dict)  # jour -> count
    hour_distribution: dict[int, int] = Field(default_factory=dict)  # heure -> count
    summary: str
    commits_analyzed: int = 0


class AgentConfig(BaseModel):
    """Configuration d'un agent"""
    type: AgentType
    command: str  # ex: "claude", "codex", "gemini"
    args: list[str] = Field(default_factory=list)  # ex: ["-p"] pour claude
    env: dict[str, str] = Field(default_factory=dict)
    timeout: int = 120


class AnalysisRequest(BaseModel):
    """Requête d'analyse complète"""
    repo_path: str
    commits_limit: int = 500
    agent: AgentConfig
    output_format: str = "terminal"  # terminal, markdown, json
    output_file: Optional[str] = None


class AgentResponse(BaseModel):
    """Réponse brute de l'agent"""
    success: bool
    content: str
    error: Optional[str] = None
    duration_ms: int