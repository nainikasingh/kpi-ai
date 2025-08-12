# intent/__init__.py
from .department_intent import handle_department_intent
from .general_intent import handle_general_intent
from .target_intent import handle_target_intent

__all__ = [
    "handle_department_intent",
    "handle_general_intent",
    "handle_target_intent",
]
