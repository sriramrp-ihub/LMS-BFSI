"""Worker bootstrap metadata for the scaffold."""

from app.core.config import AppSettings

WORKER_GROUPS = (
    "document_worker",
    "embedding_worker",
    "course_worker",
    "notification_worker",
    "export_worker",
    "cleanup_worker",
)

QUEUES = (
    "document_queue",
    "embedding_queue",
    "course_queue",
    "notification_queue",
    "export_queue",
    "cleanup_queue",
)


def bootstrap_workers(settings: AppSettings) -> dict[str, object]:
    return {
        "service": "workers",
        "status": "configured",
        "app": settings.app_name,
        "queues": QUEUES,
        "workers": WORKER_GROUPS,
    }
