"""
Buckwild Adventures — Multi-Manager Automation Runner (Upgraded)
----------------------------------------------------------------
Parent Holding Company: Buck - The System (DBA: Bucks)
Parent AI Executives:
 - Buckwild (CEO)
 - Grizzly (Compliance Manager — enforces FTC affiliate disclosure gate)

Subsidiary Crew (buckwild-adventures.com):
 - Compass (General Manager)
 - Riptide (WordPress & Web Manager)
 - Trailblazer (App & Affiliate Link Matcher via .env config)
 - SendIt (YouTube & Social Media Content Manager)

Setup:
 1. Keep this script inside your Google Drive for Desktop `buckwild_managers` folder.
 2. Configure `.env` with WordPress Application Password, Gemini API key, and real affiliate URLs.
 3. Run: `python buckwild_ceo_fixed.py`
"""

from datetime import datetime, timezone
import html
import json
import os
from pathlib import Path
from typing import Dict, List, Tuple

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# --- Core WordPress & AI Settings ---
WP_SITE_URL = os.getenv("WP_SITE_URL", "https://buckwild-adventures.com").rstrip("/")
WP_USERNAME = os.getenv("WP_USERNAME", "")
WP_APP_PASSWORD = os.getenv("WP_APP_PASSWORD", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# --- Trailblazer Affiliate Links (.env single source of truth with safe fallbacks) ---
AFFILIATE_REI_URL = os.getenv("AFFILIATE_REI_URL", "").strip() or "https://www.rei.com/"
AFFILIATE_VIATOR_URL = os.getenv("AFFILIATE_VIATOR_URL", "").strip() or "https://www.viator.com/"
AFFILIATE_PADI_URL = os.getenv("AFFILIATE_PADI_URL", "").strip() or "https://www.padi.com/"
AFFILIATE_DAN_URL = os.getenv("AFFILIATE_DAN_URL", "").strip() or "https://dan.org/"
AFFILIATE_INSTA360_URL = os.getenv("AFFILIATE_INSTA360_URL", "").strip() or "https://www.insta360.com/"

# --- Grizzly Compliance Gate Settings ---
FTC_DISCLOSURE_TEXT = os.getenv(
    "FTC_DISCLOSURE_TEXT",
    (
        "Affiliate Disclosure: This post may contain affiliate links to outdoor gear, "
        "guided experiences, dive/safety training, and camera equipment. If you purchase "
        "through these links, Buckwild Adventures (a Buck - The System brand) may earn a "
        "small commission at no extra cost to you. We only highlight gear and services we stand behind."
    ),
).strip()

PARENT_SITE_URL = os.getenv("PARENT_SITE_URL", "https://buck-thesystem.com").rstrip("/")
OPS_APP_URL = os.getenv("OPS_APP_URL", "https://app.buckwild-adventures.com").rstrip("/")

MEDIA_DIR = BASE_DIR / "media_drop"
LOG_FILE = BASE_DIR / "published_log.json"
STATUS_FILE = BASE_DIR / "status.json"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def load_published_log() -> dict:
    """Loads the synced log of already-staged media filenames."""
    if LOG_FILE.exists():
        return json.loads(LOG_FILE.read_text(encoding="utf-8"))
    return {"published_files": []}


def save_published_log(data: dict) -> None:
    """Saves the synced log back to disk (Google Drive syncs across PC/laptop)."""
    LOG_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def write_status_heartbeat(
    status: str,
    total_published_files: int,
    new_drafts_created: int,
    compliance_passed: bool,
    errors: List[str],
    pending_media_count: int = 0,
) -> None:
    """
    Exports a clean, secret-free JSON heartbeat (`status.json`) that both
    buck-thesystem.com and the Operations App can optionally read.
    """
    active_affiliates = {
        "rei_avantlink": bool(os.getenv("AFFILIATE_REI_URL", "").strip()),
        "viator": bool(os.getenv("AFFILIATE_VIATOR_URL", "").strip()),
        "padi": bool(os.getenv("AFFILIATE_PADI_URL", "").strip()),
        "dan": bool(os.getenv("AFFILIATE_DAN_URL", "").strip()),
        "insta360": bool(os.getenv("AFFILIATE_INSTA360_URL", "").strip()),
    }
    payload = {
        "system": "Buck - The System / Buckwild Adventures",
        "runner": "buckwild_ceo_fixed.py",
        "status": status,
        "last_run_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "wp_site_url": WP_SITE_URL,
        "parent_site_url": PARENT_SITE_URL,
        "ops_app_url": OPS_APP_URL,
        "total_published_files": total_published_files,
        "pending_media_count": pending_media_count,
        "new_drafts_created": new_drafts_created,
        "grizzly_ftc_disclosure_enabled": compliance_passed,
        "affiliate_env_configured": active_affiliates,
        "errors": errors,
    }
    STATUS_FILE.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def sendit_generate_caption(filename: str) -> str:
    """SendIt: Uses Gemini (if key is set) or a clean adventure template."""
    if not GEMINI_API_KEY:
        return (
            f"Fresh from our latest expedition ({filename})! Check out the gear, "
            "guided destinations, and training certifications to get out there yourself."
        )
    try:
        from google import genai

        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = (
            "You are SendIt, YouTube & Content Manager for Buckwild Adventures. "
            f"Write a punchy 2-sentence adventure caption for a photo/clip named '{filename}'. "
            "Encourage readers to gear up, book a trip, and get trained."
        )
        resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        return (resp.text or "").strip()
    except Exception as exc:
        print(f"[SendIt] Gemini fallback used ({exc})")
        return f"New Buckwild Adventures drop: {filename}. Live the adventure and go Buckwild!"


def trailblazer_get_affiliate_links() -> Dict[str, str]:
    """Trailblazer: Returns validated affiliate links from .env with safe official fallbacks."""
    links = {
        "rei": AFFILIATE_REI_URL,
        "viator": AFFILIATE_VIATOR_URL,
        "padi": AFFILIATE_PADI_URL,
        "dan": AFFILIATE_DAN_URL,
        "insta360": AFFILIATE_INSTA360_URL,
    }
    for key, url in links.items():
        if not url.startswith(("https://", "http://")):
            raise ValueError(f"[Trailblazer] Invalid URL for affiliate '{key}': {url}")
    return links


def grizzly_build_ftc_disclosure_html() -> str:
    """Grizzly Compliance Gate: Builds the required FTC affiliate disclosure HTML block."""
    safe_text = html.escape(FTC_DISCLOSURE_TEXT)
    return (
        '<div class="bw-ftc-disclosure" role="note" aria-label="Affiliate disclosure" '
        'style="margin-top:16px;padding:12px 14px;border-left:4px solid #781d28;'
        'background:#e8f2fc;color:#08172c;font-size:0.85em;line-height:1.45;border-radius:6px;">'
        f"<strong>FTC Disclosure:</strong> {safe_text}"
        "</div>"
    )


def grizzly_verify_draft_html(html_content: str) -> Tuple[bool, str]:
    """Grizzly Compliance Gate: Blocks staging if FTC disclosure or broken placeholder is detected."""
    lower = html_content.lower()
    if "creator-hero.com" in lower:
        return False, "Blocked: placeholder URL 'creator-hero.com' detected."
    if "ftc disclosure" not in lower and "affiliate disclosure" not in lower:
        return False, "Blocked: missing FTC affiliate disclosure block."
    return True, "OK"


def riptide_upload_media(file_path: Path) -> str:
    """Riptide: Uploads an image from media_drop/ to the WordPress Media Library."""
    endpoint = f"{WP_SITE_URL}/wp-json/wp/v2/media"
    suffix = file_path.suffix.lower()
    mime_map = {
        ".png": "image/png",
        ".webp": "image/webp",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
    }
    mime = mime_map.get(suffix, "image/jpeg")
    headers = {
        "Content-Disposition": f'attachment; filename="{file_path.name}"',
        "Content-Type": mime,
    }
    with file_path.open("rb") as f:
        resp = requests.post(
            endpoint,
            headers=headers,
            data=f.read(),
            auth=(WP_USERNAME, WP_APP_PASSWORD),
            timeout=30,
        )
    resp.raise_for_status()
    return resp.json()["source_url"]


def riptide_build_draft_html(title: str, image_url: str, caption: str, links: Dict[str, str]) -> str:
    """Riptide + Trailblazer + Grizzly: Builds styled WordPress draft HTML with FTC disclosure."""
    safe_title = html.escape(title)
    safe_caption = html.escape(caption)
    safe_img = html.escape(image_url, quote=True)
    ftc_block = grizzly_build_ftc_disclosure_html()

    return f"""
<div class="bw-wrap">
  <div class="bw-section bw-card">
    <span class="bw-badge">Buckwild Adventure Drop</span>
    <h3>{safe_title}</h3>
    <img src="{safe_img}" alt="{safe_title}" style="width:100%;border-radius:12px;margin:12px 0;" />
    <p>{safe_caption}</p>
    <div class="bw-actions" style="display:flex;flex-wrap:wrap;gap:10px;margin-top:12px;">
      <a class="bw-btn bw-btn-maroon" href="{html.escape(links['rei'], quote=True)}" target="_blank" rel="sponsored noopener noreferrer">Shop Pro Gear (REI)</a>
      <a class="bw-btn bw-btn-navy" href="{html.escape(links['viator'], quote=True)}" target="_blank" rel="sponsored noopener noreferrer">Book Guided Travel (Viator)</a>
      <a class="bw-btn bw-btn-ocean" href="{html.escape(links['padi'], quote=True)}" target="_blank" rel="sponsored noopener noreferrer">Start Dive Training (PADI)</a>
      <a class="bw-btn bw-btn-navy" href="{html.escape(links['dan'], quote=True)}" target="_blank" rel="sponsored noopener noreferrer">Dive Safety (DAN)</a>
      <a class="bw-btn bw-btn-maroon" href="{html.escape(links['insta360'], quote=True)}" target="_blank" rel="sponsored noopener noreferrer">Capture with Insta360</a>
    </div>
    {ftc_block}
  </div>
</div>
""".strip()


def riptide_create_draft_post(title: str, image_url: str, caption: str) -> str:
    """Riptide + Trailblazer + Grizzly: Stages a compliant WordPress draft post."""
    links = trailblazer_get_affiliate_links()
    html_content = riptide_build_draft_html(title, image_url, caption, links)

    passed, reason = grizzly_verify_draft_html(html_content)
    if not passed:
        raise RuntimeError(f"[Grizzly Compliance Gate] {reason}")

    endpoint = f"{WP_SITE_URL}/wp-json/wp/v2/posts"
    resp = requests.post(
        endpoint,
        json={"title": title, "content": html_content, "status": "draft"},
        auth=(WP_USERNAME, WP_APP_PASSWORD),
        timeout=20,
    )
    resp.raise_for_status()
    return resp.json()["link"]


def main() -> None:
    print("=== Buckwild CEO Orchestrator (Upgraded) Starting ===")
    errors: List[str] = []
    new_drafts_created = 0

    MEDIA_DIR.mkdir(exist_ok=True)
    log = load_published_log()
    seen = set(log.get("published_files", []))

    new_files = [
        p for p in sorted(MEDIA_DIR.iterdir())
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS and p.name not in seen
    ]

    if not WP_USERNAME or not WP_APP_PASSWORD:
        msg = "Setup needed: Add WP_USERNAME and WP_APP_PASSWORD to .env before staging drafts."
        print(msg)
        errors.append(msg)
        write_status_heartbeat(
            status="Needs .env Setup",
            total_published_files=len(seen),
            new_drafts_created=0,
            compliance_passed=True,
            errors=errors,
            pending_media_count=len(new_files),
        )
        return

    if not new_files:
        print("No new images in media_drop/. Export Insta360 or Google Photos shots here and run again!")
        write_status_heartbeat(
            status="Idle (Up to Date)",
            total_published_files=len(seen),
            new_drafts_created=0,
            compliance_passed=True,
            errors=errors,
            pending_media_count=0,
        )
        return

    for img in new_files:
        try:
            print(f"[SendIt] Writing caption for {img.name}...")
            caption = sendit_generate_caption(img.name)

            print(f"[Riptide] Uploading {img.name} to {WP_SITE_URL}...")
            uploaded_url = riptide_upload_media(img)

            clean_title = img.stem.replace("_", " ").replace("-", " ").title()
            print(f"[Riptide + Trailblazer + Grizzly] Staging compliant draft '{clean_title}'...")
            draft_link = riptide_create_draft_post(clean_title, uploaded_url, caption)
            print(f"Draft created: {draft_link}")

            seen.add(img.name)
            log["published_files"] = sorted(seen)
            save_published_log(log)
            new_drafts_created += 1
        except Exception as exc:
            err_msg = f"{img.name}: {exc}"
            print(f"[Error] {err_msg}")
            errors.append(err_msg)

    status = "Completed with Errors" if errors else "Healthy"
    write_status_heartbeat(
        status=status,
        total_published_files=len(seen),
        new_drafts_created=new_drafts_created,
        compliance_passed=True,
        errors=errors,
        pending_media_count=max(0, len(new_files) - new_drafts_created),
    )
    print(f"=== Run Complete | Drafts staged: {new_drafts_created} | Heartbeat written to {STATUS_FILE.name} ===")


if __name__ == "__main__":
    main()
