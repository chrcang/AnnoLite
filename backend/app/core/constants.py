LABEL_NAMES = {"positive": "正面", "negative": "负面", "neutral": "中性"}
LABEL_VALUES = tuple(LABEL_NAMES.keys())

USER_ROLES = ("admin", "annotator")

PROJECT_STATUSES = ("draft", "active", "paused", "completed", "archived")

TEXT_ITEM_STATUSES = ("pending", "in_progress", "completed", "skipped")
