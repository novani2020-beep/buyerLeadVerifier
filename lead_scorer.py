import re
from dataclasses import dataclass
from typing import List, Dict


@dataclass
class LeadPost:
    source: str
    title: str
    body: str


@dataclass
class ScoredLead:
    source: str
    title: str
    intent_score: int
    skill_score: int
    total_score: int
    matched_skills: List[str]
    matched_intent: List[str]


BUYER_INTENT_PHRASES = [
    "looking for",
    "need someone to",
    "need help with",
    "seeking a",
    "freelancer needed",
    "contractor needed",
    "willing to pay",
    "will pay",
    "budget",
    "quote",
    "hire",
    "hiring",
    "pay you",
    "help me do this",
    "want to buy",
    "looking to buy",
]

SKILL_KEYWORDS: Dict[str, List[str]] = {
    "Excel / Data Cleanup": [
        "excel", "csv", "google sheets", "spreadsheet", "data cleaning",
        "data cleansing", "deduplicate", "deduplication", "duplicates",
        "format data", "reconcile", "reconciliation", "clean up data"
    ],
    "PDF Extraction": [
        "pdf to excel", "pdf to csv", "extract pdf", "pdf data", "invoice",
        "invoices", "bank statement", "receipts", "line items", "tables from pdf"
    ],
    "Business Research & SOPs": [
        "sop", "standard operating procedure", "market research", "business plan",
        "business model", "grant", "playbook", "export", "report", "executive brief"
    ],
    "Python & Automation": [
        "python", "automate", "automation", "script", "workflow", "parse",
        "json", "rss", "scraper"
    ],
}

# Words that often indicate someone selling a service rather than hiring/buying help
SELLER_NOISE_PHRASES = [
    "i will do", "i can do", "dm me for services", "hire me", "my gig",
    "offering services", "for hire", "available for work", "check out my portfolio"
]


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower()).strip()


def score_lead(post: LeadPost) -> ScoredLead:
    combined = normalize_text(f"{post.title} {post.body}")

    matched_intent = [
        phrase for phrase in BUYER_INTENT_PHRASES if phrase in combined
    ]
    seller_hits = sum(1 for phrase in SELLER_NOISE_PHRASES if phrase in combined)

    # Base intent score: +15 per matched buyer phrase (capped at 45), minus seller noise
    intent_score = max(0, min(45, len(matched_intent) * 15) - (seller_hits * 15))

    matched_skills: List[str] = []
    raw_skill_points = 0

    for category, keywords in SKILL_KEYWORDS.items():
        hits = [kw for kw in keywords if kw in combined]
        if hits:
            matched_skills.append(f"{category} ({', '.join(hits[:2])})")
            raw_skill_points += min(20, len(hits) * 10)

    skill_score = min(55, raw_skill_points)
    total_score = intent_score + skill_score

    return ScoredLead(
        source=post.source,
        title=post.title,
        intent_score=intent_score,
        skill_score=skill_score,
        total_score=total_score,
        matched_skills=matched_skills,
        matched_intent=matched_intent,
    )


def rank_leads(posts: List[LeadPost], min_score: int = 25) -> List[ScoredLead]:
    scored = [score_lead(p) for p in posts]
    filtered = [s for s in scored if s.total_score >= min_score]
    return sorted(filtered, key=lambda x: x.total_score, reverse=True)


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
        LeadPost(
            source="RSS Feed D",
            title="Looking for logo design for a gaming channel",
            body="Need a fast gaming mascot logo for Twitch.",
        ),
    ]

    ranked = rank_leads(sample_posts, min_score=25)
    for idx, lead in enumerate(ranked, start=1):
        print(f"#{idx} [{lead.total_score}/100] {lead.title} ({lead.source})")
        print(f"    Intent: {lead.intent_score}/45 | Skills: {lead.skill_score}/55")
        print(f"    Matched Intent: {lead.matched_intent}")
        print(f"    Matched Skills: {lead.matched_skills}\n")
