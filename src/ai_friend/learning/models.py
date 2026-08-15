from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List


SOURCE_TYPES = {"paper", "book_chapter", "article", "post", "transcript", "note", "chat_export", "course", "other"}
QUESTION_PROFILES = {"conceptual", "language"}
QUESTION_FAMILIES = {"recall", "explain", "apply", "connect", "recognition", "production", "cloze", "usage"}
DIFFICULTIES = {"easy", "medium", "hard"}
RELATIONS = {"related_to", "contrasts_with", "supports", "extends", "example_of", "applies_to"}


@dataclass(frozen=True)
class ValidationIssue:
    field: str
    message: str
    severity: str = "error"

    def render(self) -> str:
        return f"{self.field}: {self.message}"


@dataclass
class SourceMetadata:
    document_id: str
    source_type: str
    title: str
    authors: List[str] = field(default_factory=list)
    publication_date: str = ""
    doi_or_url: str = ""
    original_file: str = ""
    checksum_sha256: str = ""

    def validate(self) -> List[ValidationIssue]:
        issues = []
        if not re.fullmatch(r"doc-[a-f0-9]{16,64}", self.document_id):
            issues.append(ValidationIssue("source.document_id", "must be a stable doc- identifier"))
        if self.source_type not in SOURCE_TYPES:
            issues.append(ValidationIssue("source.source_type", f"must be one of {sorted(SOURCE_TYPES)}"))
        if not self.title.strip():
            issues.append(ValidationIssue("source.title", "is required"))
        if self.checksum_sha256 and not re.fullmatch(r"[a-f0-9]{64}", self.checksum_sha256):
            issues.append(ValidationIssue("source.checksum_sha256", "must be a full SHA-256 checksum"))
        return issues


@dataclass
class ReviewQuestion:
    question_id: str
    family: str
    question: str
    answer: str
    source_location: str
    concepts: List[str] = field(default_factory=list)
    difficulty: str = "medium"
    status: str = "candidate"

    def validate(self, profile: str) -> List[ValidationIssue]:
        issues = []
        allowed = {"recall", "explain", "apply", "connect"} if profile == "conceptual" else {"recognition", "production", "cloze", "usage"}
        if self.family not in allowed:
            issues.append(ValidationIssue("question.family", f"{self.family!r} is not valid for {profile}"))
        if not self.question.strip():
            issues.append(ValidationIssue("question.question", "is required"))
        if not self.answer.strip():
            issues.append(ValidationIssue("question.answer", "is required; open questions are not review questions"))
        if not self.source_location.strip():
            issues.append(ValidationIssue("question.source_location", "is required; use 'unknown' when unavailable"))
        if self.difficulty not in DIFFICULTIES:
            issues.append(ValidationIssue("question.difficulty", f"must be one of {sorted(DIFFICULTIES)}"))
        if self.status != "candidate":
            issues.append(ValidationIssue("question.status", "must remain candidate until human approval"))
        return issues


@dataclass
class TopicProposal:
    topic_path: str
    rationale: str
    confidence: float
    requires_new_folder: bool = False

    def validate(self) -> List[ValidationIssue]:
        issues = []
        clean = self.topic_path.strip().strip("/")
        if not clean or ".." in clean or not re.fullmatch(r"[a-z0-9][a-z0-9/_-]*", clean):
            issues.append(ValidationIssue("topic.topic_path", "must be a safe lowercase relative path"))
        if clean and clean.split("/")[0] not in {"ai", "philosophy"}:
            issues.append(ValidationIssue("topic.topic_path", "top-level topic is not currently approved"))
        if not self.rationale.strip():
            issues.append(ValidationIssue("topic.rationale", "is required"))
        if not 0.0 <= self.confidence <= 1.0:
            issues.append(ValidationIssue("topic.confidence", "must be between 0 and 1"))
        return issues


@dataclass
class StudyPackage:
    package_id: str
    source: SourceMetadata
    question_profile: str
    suggested_topics: List[TopicProposal]
    summary: str
    core_claims: List[Dict[str, str]] = field(default_factory=list)
    key_concepts: List[Dict[str, str]] = field(default_factory=list)
    connections: List[Dict[str, str]] = field(default_factory=list)
    open_questions: List[str] = field(default_factory=list)
    review_questions: List[ReviewQuestion] = field(default_factory=list)
    prepared_by: str = ""
    prepared_at: str = ""

    def validate(self) -> List[ValidationIssue]:
        issues = self.source.validate()
        if not re.fullmatch(r"pkg-[a-f0-9]{16,64}", self.package_id):
            issues.append(ValidationIssue("package.package_id", "must be a stable pkg- identifier"))
        if self.question_profile not in QUESTION_PROFILES:
            issues.append(ValidationIssue("package.question_profile", f"must be one of {sorted(QUESTION_PROFILES)}"))
        if not self.summary.strip():
            issues.append(ValidationIssue("package.summary", "is required"))
        if not self.suggested_topics:
            issues.append(ValidationIssue("package.suggested_topics", "at least one topic candidate is required"))
        for index, topic in enumerate(self.suggested_topics):
            issues.extend(_prefix(topic.validate(), f"suggested_topics[{index}]") )
        for index, question in enumerate(self.review_questions):
            issues.extend(_prefix(question.validate(self.question_profile), f"review_questions[{index}]") )
        for index, connection in enumerate(self.connections):
            if connection.get("relation") not in RELATIONS:
                issues.append(ValidationIssue(f"connections[{index}].relation", f"must be one of {sorted(RELATIONS)}"))
        return issues

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class InboxItem:
    item_id: str
    relative_path: str
    suffix: str
    size_bytes: int
    checksum_sha256: str
    document_id: str
    title_guess: str
    source_type_guess: str
    status: str = "unreviewed"
    exact_duplicate_of: List[str] = field(default_factory=list)
    likely_duplicate_of: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    def validate(self) -> List[ValidationIssue]:
        issues = []
        if not self.relative_path or self.relative_path.startswith("/") or ".." in self.relative_path.split("/"):
            issues.append(ValidationIssue("inbox.relative_path", "must stay inside learning/inbox"))
        if not re.fullmatch(r"[a-f0-9]{64}", self.checksum_sha256):
            issues.append(ValidationIssue("inbox.checksum_sha256", "is invalid"))
        if self.status not in {"unreviewed", "staged", "approved", "rejected", "imported"}:
            issues.append(ValidationIssue("inbox.status", "is not recognized"))
        return issues

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class IngestionBatch:
    batch_id: str
    created_at: str
    items: List[InboxItem]
    status: str = "preview"

    def validate(self) -> List[ValidationIssue]:
        issues = []
        if self.status not in {"preview", "awaiting_approval", "approved", "applied", "cancelled"}:
            issues.append(ValidationIssue("batch.status", "is not recognized"))
        if not self.items:
            issues.append(ValidationIssue("batch.items", "contains no supported inbox files", severity="warning"))
        for index, item in enumerate(self.items):
            issues.extend(_prefix(item.validate(), f"items[{index}]") )
        return issues

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class WeeklyIntegration:
    integration_id: str
    week_key: str
    status: str = "draft"
    included_document_ids: List[str] = field(default_factory=list)
    main_ideas: List[str] = field(default_factory=list)
    recalled_and_understood: List[str] = field(default_factory=list)
    difficult_or_unresolved: List[str] = field(default_factory=list)
    interests_and_reactions: List[str] = field(default_factory=list)
    connections: List[Dict[str, str]] = field(default_factory=list)
    open_questions: List[str] = field(default_factory=list)
    follow_up_research: List[str] = field(default_factory=list)
    candidate_review_questions: List[ReviewQuestion] = field(default_factory=list)

    def validate(self) -> List[ValidationIssue]:
        issues = []
        if not re.fullmatch(r"\d{4}-W\d{2}", self.week_key):
            issues.append(ValidationIssue("weekly.week_key", "must use YYYY-Www"))
        if self.status not in {"draft", "in_conversation", "completed", "verified"}:
            issues.append(ValidationIssue("weekly.status", "is not recognized"))
        if self.status in {"completed", "verified"} and not self.included_document_ids:
            issues.append(ValidationIssue("weekly.included_document_ids", "completed integration needs at least one source"))
        return issues

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def _prefix(issues: List[ValidationIssue], prefix: str) -> List[ValidationIssue]:
    return [ValidationIssue(f"{prefix}.{issue.field}", issue.message, issue.severity) for issue in issues]


def render_issues(issues: List[ValidationIssue]) -> List[str]:
    return [issue.render() for issue in issues]
