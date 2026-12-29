"""
Buck - The System — Lightweight Hybrid Orchestrator Wrapper
-----------------------------------------------------------
Parent Holding Company: Buck - The System (DBA: Bucks)
Parent AI Executives:
 - Buckwild (CEO) — routes venture ideas & triggers weekly runs
 - Grizzly (Compliance Manager) — mandatory Pre-Launch Compliance Gate

Purpose:
  Thin, zero-bloat wrapper around `buckwild_ceo_fixed.py` that adds:
  1. A local `venture_gate_log.json` status check showing which ventures are
     Active vs. Parked (prevents building parked DBAs prematurely).
  2. A clean `--check-only` mode for weekly Buckwild/Grizzly status checks.
  3. Delegation to `buckwild_ceo_fixed.main()` for Buckwild Adventures staging.

Usage:
  python bucks_orchestrator.py --check-only   # Check gates & status without posting
  python bucks_orchestrator.py --run-buckwild # Check gates, then stage WordPress drafts
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent
GATE_LOG_FILE = BASE_DIR / "venture_gate_log.json"

DEFAULT_VENTURES = {
    "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "policy": "No venture advances to build/monetization without official source links + Grizzly Gate clearance.",
    "ventures": [
        {
            "name": "Buckwild Adventures",
            "domain": "buckwild-adventures.com",
            "status": "ACTIVE_FLAGSHIP",
            "dba_filed": True,
            "grizzly_gate_cleared": True,
            "automation_enabled": True,
            "notes": "Existing 2024 DBA. Affiliate-only travel links cleared with FTC disclosure gate.",
        },
        {
            "name": "The Doe Style",
            "domain": "thedoe-style.com",
            "status": "PARKED_DO_NOT_BUILD",
            "dba_filed": False,
            "grizzly_gate_cleared": False,
            "automation_enabled": False,
            "notes": "DO NOT BUILD until LA County FBN filed + Grizzly Gate cleared.",
        },
        {
            "name": "The Buck Stops Here",
            "domain": "buck-stopshere.com",
            "status": "PARKED_DO_NOT_BUILD",
            "dba_filed": False,
            "grizzly_gate_cleared": False,
            "automation_enabled": False,
            "notes": "DO NOT BUILD until LA County FBN filed + Grizzly Gate cleared.",
        },
        {
            "name": "Buck Up",
            "domain": "buck-up.org",
            "status": "PARKED_DO_NOT_BUILD",
            "dba_filed": False,
            "grizzly_gate_cleared": False,
            "automation_enabled": False,
            "notes": "DO NOT BUILD until LA County FBN filed + Grizzly Gate cleared.",
        },
        {
            "name": "Bang for Your Buck",
            "domain": "bangforyour-buck.com",
            "status": "PARKED_DO_NOT_BUILD",
            "dba_filed": False,
            "grizzly_gate_cleared": False,
            "automation_enabled": False,
            "notes": "DO NOT BUILD until LA County FBN filed + Grizzly Gate cleared.",
        },
    ],
}


def load_or_init_gate_log() -> dict:
    """Loads venture_gate_log.json, creating a safe default if missing."""
    if GATE_LOG_FILE.exists():
        return json.loads(GATE_LOG_FILE.read_text(encoding="utf-8"))
    GATE_LOG_FILE.write_text(json.dumps(DEFAULT_VENTURES, indent=2), encoding="utf-8")
    return DEFAULT_VENTURES


def print_gate_summary(gate_data: dict) -> dict:
    """Prints a crisp Buckwild (CEO) + Grizzly (Compliance Gate) summary."""
    print("=== Buck - The System | Venture Gate Status ===")
    active_flagship = None
    for v in gate_data.get("ventures", []):
        flag = "CLEARED" if v.get("grizzly_gate_cleared") else "HOLD / PARKED"
        print(f" - {v['name']} ({v['domain']}): {v['status']} | Grizzly Gate: {flag}")
        if v.get("name") == "Buckwild Adventures":
            active_flagship = v
    return active_flagship or {}


def run_buckwild_pipeline() -> int:
    """Delegates media staging to buckwild_ceo_fixed.py in the same folder."""
    try:
        import buckwild_ceo_fixed
    except ImportError:
        print(
            "[Orchestrator] Could not import buckwild_ceo_fixed.py. "
            "Place both bucks_orchestrator.py and buckwild_ceo_fixed.py in the same folder."
        )
        return 1
    buckwild_ceo_fixed.main()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Buck - The System lightweight orchestrator")
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--check-only",
        action="store_true",
        help="Show venture gate status without running WordPress staging.",
    )
    group.add_argument(
        "--run-buckwild",
        action="store_true",
        help="Verify Buckwild Adventures gate clearance, then run buckwild_ceo_fixed.py.",
    )
    args = parser.parse_args()

    gate_data = load_or_init_gate_log()
    flagship = print_gate_summary(gate_data)

    if args.check_only or not args.run_buckwild:
        print("\nCheck-only complete. Use `--run-buckwild` to stage drafts for Buckwild Adventures.")
        return 0

    if not flagship.get("grizzly_gate_cleared") or not flagship.get("automation_enabled"):
        print("[Grizzly Gate] Blocked: Buckwild Adventures is not cleared for automation.")
        return 2

    print("\n[Buckwild CEO -> Compass GM] Gate cleared. Launching buckwild_ceo_fixed.py...")
    return run_buckwild_pipeline()


if __name__ == "__main__":
    sys.exit(main())
