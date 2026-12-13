"""Aggregate export of all SQLAlchemy models for Alembic metadata discovery."""

from app.models.assessment import MasteryRecord, Question, Quiz, QuizAttempt, SubmittedAnswer
from app.models.curriculum import Course, Subject, Topic, TopicPrerequisite
from app.models.document import Document, DocumentAsset, DocumentChunk
from app.models.dynamic_learning import (
    DynamicKnowledgeGraph,
    DynamicLabExperience,
    LearningSession,
)
from app.models.laboratory import Simulation, SimulationSavedState, ThreeDAsset
from app.models.learning import BackgroundJob, Collection, LearningEvent, Recommendation, SavedItem
from app.models.lesson import Lesson, LessonAsset, LessonChapter, LessonScene
from app.models.tutor import Conversation, Message
from app.models.user import (
    RefreshToken,
    Subscription,
    User,
    UserPreference,
    UserProviderCredential,
)

__all__ = [
    "BackgroundJob",
    "Collection",
    "Conversation",
    "Course",
    "Document",
    "DocumentAsset",
    "DocumentChunk",
    "DynamicKnowledgeGraph",
    "DynamicLabExperience",
    "LearningEvent",
    "LearningSession",
    "Lesson",
    "LessonAsset",
    "LessonChapter",
    "LessonScene",
    "MasteryRecord",
    "Message",
    "Question",
    "Quiz",
    "QuizAttempt",
    "Recommendation",
    "RefreshToken",
    "SavedItem",
    "Simulation",
    "SimulationSavedState",
    "Subject",
    "SubmittedAnswer",
    "Subscription",
    "ThreeDAsset",
    "Topic",
    "TopicPrerequisite",
    "User",
    "UserPreference",
    "UserProviderCredential",
]
