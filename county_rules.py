"""Finds a county's siting rules with Claude and web search, then checks the answer."""
import json
import math
import re
from datetime import datetime, timezone

DEFAULT_MODEL = "claude-sonnet-5-6"

STATES = dict(zip(
    "AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split(),
    "Alabama,Alaska,Arizona,Arkansas,California,Colorado,Connecticut,Delaware,District of Columbia,Florida,Georgia,Hawaii,Idaho,Illinois,Indiana,Iowa,Kansas,Kentucky,Louisiana,Maine,Maryland,Massachusetts,Michigan,Minnesota,Mississippi,Missouri,Montana,Nebraska,Nevada,New Hampshire,New Jersey,New Mexico,New York,North Carolina,North Dakota,Ohio,Oklahoma,Oregon,Pennsylvania,Rhode Island,South Carolina,South Dakota,Tennessee,Texas,Utah,Vermont,Virginia,Washington,West Virginia,Wisconsin,Wyoming".split(",")))

# key: (meaning, highest value accepted)
FIELDS = {
    "sProp": ("solar setback to property line, ft", 20000),
    "sRoad": ("solar setback to road right-of-way, ft", 20000),
    "sRes": ("solar setback to residence, ft", 20000),
    "sWet": ("solar setback to wetland or stream, ft", 20000),
    "hgt": ("solar height limit, ft", 200),
    "buf": ("solar planted buffer width, ft", 2000),
    "bProp": ("battery storage setback to property line, ft", 20000),
    "bRoad": ("battery storage setback to road right-of-way, ft", 20000),
    "bRes": ("battery storage setback to residence, ft", 20000),
    "noise": ("noise limit at the receiving property or home, dBA", 100),
    "wProp": ("wind setback to property line, multiple of tip height", 20),
    "wPropMin": ("wind minimum setback to property line, ft", 20000),
    "wRoad": ("wind setback to road, multiple of tip height", 20),
    "wRes": ("wind setback to residence, multiple of tip height", 20),
    "wResMin": ("wind minimum setback to residence, ft", 20000),
    "dProp": ("data center setback to property line, ft", 20000),
    "dRoad": ("data center setback to road right-of-way, ft", 20000),
    "dRes": ("data center setback to residence, ft", 20000),
}


def today():
    return datetime.now(timezone.utc).date().isoformat()


def check_place(county, state):
    if state not in STATES:
        raise ValueError("Unknown state")
    if not isinstance(county, str) or not re.fullmatch(r"[^\W\d_][\w .,'()-]{1,59}", county):
        raise ValueError("Unexpected county name")
    return county.strip(), state


def prompt(county, state):
    keys = "\n".join(f"- {k}: {meaning}" for k, (meaning, _) in FIELDS.items())
    return f"""Search the web for the current zoning or siting ordinance for utility-scale solar, battery energy storage, wind energy and data centers in {county}, {STATES[state]}. Prefer the county code itself, then state law that binds the county, then official county documents.

End your reply with one JSON object and nothing after it:
{{"found": true or false, "title": "name and section of the main ordinance", "url": "https link to the main source", "date": "adoption or amendment date if stated", "note": "one or two plain sentences on limits, moratorium, size caps or doubt", "values": {{...}}}}

In values, use only these keys and plain numbers. Leave out any key the sources do not state. Setbacks are for nonparticipating neighbors. Do not guess.
{keys}"""


def parse(text):
    """Take the last JSON object with a "found" key and keep only values that make sense."""
    decoder, data = json.JSONDecoder(), None
    for match in re.finditer(r"\{", text):
        try:
            item, _ = decoder.raw_decode(text[match.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict) and "found" in item:
            data = item
    if data is None:
        raise ValueError("No JSON in the reply")
    raw = data.get("values") if isinstance(data.get("values"), dict) else {}
    values = {k: raw[k] for k, (_, top) in FIELDS.items()
              if isinstance(raw.get(k), (int, float)) and not isinstance(raw.get(k), bool)
              and math.isfinite(raw[k]) and 0 <= raw[k] <= top}
    url = str(data.get("url") or "")
    return {"found": bool(data["found"]) and bool(values),
            "title": str(data.get("title") or "")[:160],
            "url": url if url.startswith("https://") else "",
            "date": str(data.get("date") or "")[:40],
            "note": str(data.get("note") or "")[:400],
            "values": values}


def look_up(county, state, api_key, model=DEFAULT_MODEL):
    import anthropic

    client = anthropic.Anthropic(api_key=api_key, timeout=200, max_retries=1)
    messages = [{"role": "user", "content": prompt(county, state)}]
    text = ""
    for _ in range(4):
        reply = client.messages.create(
            model=model, max_tokens=4000, messages=messages,
            tools=[{"type": "web_search_20250305", "name": "web_search", "max_uses": 6}])
        text += "".join(block.text for block in reply.content if block.type == "text")
        if reply.stop_reason != "pause_turn":
            break
        messages.append({"role": "assistant", "content": reply.content})
    return parse(text)
