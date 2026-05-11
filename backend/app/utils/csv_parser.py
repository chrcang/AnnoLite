import csv
import io
import logging

logger = logging.getLogger(__name__)


def parse_csv(text: str, has_header: bool = True, content_column: str = "content",
              external_id_column: str = "external_id") -> list[dict]:
    text = text.lstrip("\ufeff")
    reader = csv.reader(io.StringIO(text))
    items = []

    if has_header:
        try:
            headers = next(reader)
        except StopIteration:
            return []
        content_idx = None
        ext_id_idx = None
        for i, h in enumerate(headers):
            h_lower = h.strip().lower()
            if h_lower == content_column.lower():
                content_idx = i
            if h_lower == external_id_column.lower():
                ext_id_idx = i
        if content_idx is None:
            logger.warning("CSV 列 '%s' 未找到，回退使用第一列作为内容", content_column)
            content_idx = 0
        if ext_id_idx is None:
            logger.warning("CSV 列 '%s' 未找到，回退使用第二列作为外部 ID", external_id_column)
            ext_id_idx = 1 if len(headers) > 1 else None
    else:
        content_idx = 0
        ext_id_idx = 1

    for row in reader:
        if not row:
            continue
        content = row[content_idx].strip() if content_idx < len(row) else ""
        external_id = row[ext_id_idx].strip() if ext_id_idx is not None and ext_id_idx < len(row) else None
        items.append({"content": content, "external_id": external_id})

    return items


def parse_txt(text: str) -> list[dict]:
    items = []
    for line in text.splitlines():
        content = line.strip()
        if content:
            items.append({"content": content, "external_id": None})
    return items
