import enum


class Role(enum.Enum):
    TEACHER = "TEACHER"
    STUDENT = "STUDENT"


class Difficulty(enum.Enum):
    EASY = "EASY"
    MEDIUM = "MEDIUM"
    HARD = "HARD"


class QuestionSource(enum.Enum):
    MANUAL = "MANUAL"
    FILE = "FILE"
    OPENTDB = "OPENTDB"


class AttemptStatus(enum.Enum):
    IN_PROGRESS = "IN_PROGRESS"
    SUBMITTED = "SUBMITTED"
    REJECTED_LATE = "REJECTED_LATE"
    EXPIRED = "EXPIRED"


class ImportSourceType(enum.Enum):
    CSV = "CSV"
    JSON = "JSON"
    OPENTDB = "OPENTDB"


class ImportStatus(enum.Enum):
    COMPLETED = "COMPLETED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
