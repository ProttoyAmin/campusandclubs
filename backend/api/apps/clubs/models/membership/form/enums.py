from django.db import models

class ApplicationStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    # A reviewer approved it, and the club requires an interview first.
    # TODO: interview scheduling; approving again admits the member.
    INTERVIEW_SCHEDULED = "interview_scheduled", "Interview Scheduled"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    WITHDRAWN = "withdrawn", "Withdrawn"

class QuestionType(models.TextChoices):
    SHORT_TEXT = "short_text", "Short Text"
    LONG_TEXT = "long_text", "Long Text"
    NUMBER = "number", "Number"
    EMAIL = "email", "Email"
    URL = "url", "URL"
    SINGLE_CHOICE = "single_choice", "Single Choice"
    MULTIPLE_CHOICE = "multiple_choice", "Multiple Choice"

# An application that is still being decided (blocks a second one).
OPEN_APPLICATION_STATUSES = (ApplicationStatus.PENDING, ApplicationStatus.INTERVIEW_SCHEDULED)
