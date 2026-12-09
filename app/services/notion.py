"""Optional export of screened candidates to a Notion database."""
import logging

from app.config import get_settings

logger = logging.getLogger(__name__)
_NOTION_TEXT_LIMIT = 2000


def _paragraphs(text: str) -> list[dict]:
    """Notion rich_text is limited to 2000 chars per block: split long text."""
    chunks = [text[i:i + _NOTION_TEXT_LIMIT] for i in range(0, len(text), _NOTION_TEXT_LIMIT)] or [""]
    return [{"object": "block", "type": "paragraph",
             "paragraph": {"rich_text": [{"type": "text", "text": {"content": c}}]}} for c in chunks]


def _heading(text: str) -> dict:
    return {"object": "block", "type": "heading_2",
            "heading_2": {"rich_text": [{"type": "text", "text": {"content": text}}]}}


def export_candidate_to_notion(name: str, email: str | None, score: int, swot: str, research: str) -> bool:
    s = get_settings()
    if not s.notion_api_key or not s.notion_database_id:
        return False
    from notion_client import Client

    properties = {
        "Name": {"title": [{"text": {"content": name[:200] or "Unknown Candidate"}}]},
        "Score": {"number": score},
    }
    if email and "@" in email:  # Notion rejects invalid emails, which used to fail the whole page
        properties["Email"] = {"email": email}
    try:
        Client(auth=s.notion_api_key).pages.create(
            parent={"database_id": s.notion_database_id},
            properties=properties,
            children=[_heading("SWOT Analysis"), *_paragraphs(swot),
                      _heading("Web Research"), *_paragraphs(research)],
        )
        return True
    except Exception as exc:
        logger.warning("Notion export failed for %s: %s", name, exc)
        return False
