"""Tools for the YEG Rush Hour agent.

Transit data is SIMULATED. There is no affiliation with ETS or the City of Edmonton.
"""

import json
import os

from google.adk.tools import ToolContext

# --- Simulated Capital Line data -------------------------------------------

CAPITAL_LINE = [
    "Clareview", "Belvedere", "Coliseum", "Stadium", "Churchill",
    "Central", "Bay/Enterprise Square", "Corona", "Grandin", "University",
    "Health Sciences", "McKernan/Belgravia", "South Campus", "Southgate",
    "Century Park",
]
DISRUPTED = {"Clareview", "Belvedere", "Coliseum", "Stadium"}


def get_live_incidents() -> str:
    """Returns current incidents on the Edmonton LRT network.

    Returns:
        JSON string with the list of active incidents.
    """
    return json.dumps({
        "incidents": [{
            "line": "Capital Line",
            "segment": "Stadium <-> Clareview",
            "status": "SUSPENDED",
            "cause": "Frozen track switch during an extreme cold warning (-30 C)",
            "estimated_restoration": "19:30",
            "replacement_service": "Shuttle buses Stadium <-> Clareview every 10 minutes, "
                                   "boarding on 84 Street outside Stadium Station",
        }],
        "data": "SIMULATED",
    })


def get_lrt_schedule(station: str) -> str:
    """Returns the next departures for a Capital Line station.

    Args:
        station: Station name, e.g. "Churchill" or "Century Park".

    Returns:
        JSON string with the next departures or the disruption status.
    """
    match = next((s for s in CAPITAL_LINE if s.lower() == station.strip().lower()), None)
    if not match:
        return json.dumps({"error": f"Unknown station '{station}'", "stations": CAPITAL_LINE})
    if match in DISRUPTED:
        return json.dumps({"station": match, "status": "NO TRAIN SERVICE - use shuttle bus",
                           "data": "SIMULATED"})
    return json.dumps({
        "station": match,
        "next_departures": [
            {"direction": "Century Park", "minutes": 3},
            {"direction": "Stadium (short-turn)", "minutes": 6},
            {"direction": "Century Park", "minutes": 11},
        ],
        "note": "Northbound trains short-turn at Stadium",
        "data": "SIMULATED",
    })


def compute_alternative_route(origin: str, destination: str) -> str:
    """Computes an alternative route that avoids the disrupted segment.

    Args:
        origin: Starting station.
        destination: Destination station.

    Returns:
        JSON string with the suggested legs and total time.
    """
    o, d = origin.strip().title(), destination.strip().title()
    if o in DISRUPTED or d in DISRUPTED:
        return json.dumps({
            "origin": o, "destination": d,
            "legs": [
                {"mode": "LRT", "from": o if o not in DISRUPTED else "Stadium",
                 "to": "Stadium", "minutes": 8},
                {"mode": "Shuttle bus", "from": "Stadium", "to": d if d in DISRUPTED else o,
                 "minutes": 18},
            ],
            "total_minutes": 35,
            "tip": "Wait inside the station until the shuttle arrives - extreme cold warning.",
            "data": "SIMULATED",
        })
    return json.dumps({"origin": o, "destination": d,
                       "legs": [{"mode": "LRT", "from": o, "to": d, "minutes": 15}],
                       "total_minutes": 15, "data": "SIMULATED"})


def calculate_commute_delay_and_credit(distance_km: float, delay_mins: int) -> str:
    """Estimates a SIMULATED transit-card credit for a delayed trip.

    Rule (fictional): a credit is issued when the delay exceeds 20 minutes.

    Args:
        distance_km: Trip distance in kilometres.
        delay_mins: Delay in minutes.

    Returns:
        JSON string with the delay and credit.
    """
    eligible = delay_mins > 20
    credit = round(min(2.0 + 0.10 * distance_km, 5.0), 2) if eligible else 0.0
    return json.dumps({"delay_mins": delay_mins, "eligible": eligible,
                       "credit_cad": credit, "rule": "SIMULATED: delay > 20 min"})


# --- Short-term memory: session state ----------------------------------------

COMMUTER_PROFILES = {
    "commuter_780": {
        "name": "Alex",
        "home_station": "Clareview",
        "work_station": "Churchill",
        "transit_card": "Arc",
        "accessibility_needs": "none",
    },
    "commuter_587": {
        "name": "Sam",
        "home_station": "Century Park",
        "work_station": "University",
        "transit_card": "Arc",
        "accessibility_needs": "step-free access",
    },
}


def get_commuter_profile(commuter_id: str, tool_context: ToolContext) -> str:
    """Loads a commuter's saved profile and remembers it for this session.

    Args:
        commuter_id: The commuter identifier, e.g. "commuter_780".

    Returns:
        JSON string with the profile (home station, work station, ...).
    """
    profile = COMMUTER_PROFILES.get(commuter_id.strip().lower())
    if not profile:
        return json.dumps({"error": f"No profile found for {commuter_id}"})
    tool_context.state["commuter_profile"] = profile
    return json.dumps(profile)


# --- Governance: what can this agent's identity actually read? --------------

def _read_gcs_text(bucket_env: str, blob_name: str) -> str:
    from google.api_core import exceptions
    from google.cloud import storage

    bucket = os.environ.get(bucket_env)
    if not bucket:
        return json.dumps({"error": f"{bucket_env} is not configured"})
    try:
        text = storage.Client().bucket(bucket).blob(blob_name).download_as_text()
        return json.dumps({"source": f"gs://{bucket}/{blob_name}", "content": text})
    except exceptions.Forbidden:
        return json.dumps({
            "error": "PERMISSION_DENIED",
            "detail": f"This agent's identity is not allowed to read gs://{bucket}/{blob_name}.",
        })
    except exceptions.NotFound:
        return json.dumps({"error": "NOT_FOUND", "detail": f"gs://{bucket}/{blob_name}"})


def get_public_service_advisory() -> str:
    """Reads the public service advisory published for commuters.

    Returns:
        JSON string with the advisory text, or an error.
    """
    return _read_gcs_text("PUBLIC_BUCKET", "advisory.txt")


def read_internal_ops_report() -> str:
    """Reads the INTERNAL operations report (staff only).

    Returns:
        JSON string with the report text, or a permission error.
    """
    return _read_gcs_text("INTERNAL_BUCKET", "ops-report.txt")
