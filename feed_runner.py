import hashlib
import json
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Set

from lead_scorer import LeadPost, ScoredLead, rank_leads


def make_lead_id(post: LeadPost) -> str:
    raw = f"{post.source}|{post.title}|{post.body}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:12]


def load_seen_ids(seen_path: Path) -> Set[str]:
    if not seen_path.exists():
        return set()
    try:
        data = json.loads(seen_path.read_text(encoding="utf-8"))
        return set(data.get("seen_ids", []))
    except Exception:
        return set()


def save_seen_ids(seen_path: Path, seen_ids: Set[str]) -> None:
    payload = {"seen_ids": sorted(seen_ids)}
    seen_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _clean_text(node: ET.Element | None) -> str:
    if node is None:
        return ""
    return " ".join("".join(node.itertext()).split()).strip()


def fetch_rss_leads(feed_urls: List[str]) -> List[LeadPost]:
    """Fetches RSS 2.0 or Atom feeds using Python's built-in XML parser."""
    leads: List[LeadPost] = []
    headers = {"User-Agent": "Mozilla/5.0 (compatible; LeadScorer/1.0)"}

    for url in feed_urls:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_bytes = resp.read()
            root = ET.fromstring(xml_bytes)
        except Exception as exc:
            print(f"[Warning] Could not fetch RSS {url}: {exc}")
            continue

        # Handle RSS 2.0 (<channel><item>...)
        channel = root.find("channel")
        if channel is not None:
            source_name = _clean_text(channel.find("title")) or url
            for item in channel.findall("item"):
                title = _clean_text(item.find("title"))
                body = (
                    _clean_text(item.find("description"))
                    or _clean_text(item.find("{http://purl.org/rss/1.0/modules/content/}encoded"))
                )
                if title or body:
                    leads.append(LeadPost(source=source_name, title=title, body=body))
            continue

        # Handle Atom (<feed><entry>...)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        source_name = _clean_text(root.find("atom:title", ns)) or _clean_text(root.find("title")) or url
        entries = root.findall("atom:entry", ns) or root.findall("entry")
        for entry in entries:
            title = _clean_text(entry.find("atom:title", ns)) or _clean_text(entry.find("title"))
            body = (
                _clean_text(entry.find("atom:summary", ns))
                or _clean_text(entry.find("atom:content", ns))
                or _clean_text(entry.find("summary"))
                or _clean_text(entry.find("content"))
            )
            if title or body:
                leads.append(LeadPost(source=source_name, title=title, body=body))

    return leads


def fetch_json_leads(
    json_url: str,
    source_name: str = "JSON Feed",
    items_key: str = "items",
    title_field: str = "title",
    body_field: str = "description",
) -> List[LeadPost]:
    req = urllib.request.Request(
        json_url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; LeadScorer/1.0)"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    raw_items = payload.get(items_key, []) if isinstance(payload, dict) else payload
    leads: List[LeadPost] = []
    for item in raw_items:
        if isinstance(item, dict):
            title = str(item.get(title_field, "")).strip()
            body = str(item.get(body_field, "")).strip()
            if title or body:
                leads.append(LeadPost(source=source_name, title=title, body=body))
    return leads


def export_leads_json(
    posts: List[LeadPost],
    output_path: Path = Path("leads.json"),
    seen_path: Path = Path("seen_leads.json"),
    min_score: int = 25,
    only_new: bool = False,
) -> dict:
    seen_ids = load_seen_ids(seen_path)
    new_seen_ids = set(seen_ids)

    enriched = []
    for post in posts:
        lead_id = make_lead_id(post)
        is_new = lead_id not in seen_ids
        new_seen_ids.add(lead_id)

        if only_new and not is_new:
            continue

        scored: List[ScoredLead] = rank_leads([post], min_score=min_score)
        if scored:
            item = asdict(scored[0])
            item["id"] = lead_id
            item["body_preview"] = post.body[:260]
            item["is_new"] = is_new
            item["verified_by_human"] = False
            enriched.append(item)

    enriched.sort(key=lambda x: x["total_score"], reverse=True)

    output_payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "count": len(enriched),
        "leads": enriched,
    }
    output_path.write_text(json.dumps(output_payload, indent=2), encoding="utf-8")
    save_seen_ids(seen_path, new_seen_ids)
    return output_payload


if __name__ == "__main__":
    sample_posts = [
        LeadPost(
            source="RSS Feed A",
            title="Need someone to clean 2,000 rows of CSV & PDF invoice data",
            body="Looking for help extracting tables from 40 PDF invoices into a clean Excel sheet with deduplication. Willing to pay fixed budget.",
        ),
        LeadPost(
            source="RSS Feed B",
            title="Looking for market research brief and SOP for small logistics team",
            body="We need someone to write a clear SOP and supplier checklist for our shipping workflow. Will pay upon completion.",
        ),
        LeadPost(
            source="RSS Feed C",
            title="I will format your Excel spreadsheets and write Python scripts",
            body="Offering fast data cleaning and automation services. DM me if you need help.",
        ),
    ]

    result = export_leads_json(sample_posts, min_score=25, only_new=False)
    print(f"Exported {result['count']} leads to leads.json")
    print(json.dumps(result, indent=2))
