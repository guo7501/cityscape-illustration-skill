#!/usr/bin/env python3
"""
compile_prompt.py - turn an approved design_state YAML into a generator prompt.

It is also the bouncer. No prompt comes out unless:
  * all six approval gates are true  (or you pass --draft and accept the banner)
  * the palette has at most two inks
  * there are 1-2 hero landmarks
  * no two people in the roster are clones (same activity + pose)

Usage
-----
  python tools/compile_prompt.py examples/moscow-idaho.yaml
  python tools/compile_prompt.py examples/moscow-idaho.yaml --adapter midjourney
  python tools/compile_prompt.py examples/college-station-v3.1.yaml   # watch it refuse

Adapters: natural (GPT Image / Gemini / Ideogram / Seedream), midjourney, sd
(positive + negative prompt for diffusion UIs).
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

import yaml

GATES = ["brief", "landmarks", "canvas", "palette", "composition", "final_prompt"]

STYLE_CLAUSE = (
    "expressive pressure-sensitive hand-drawn ink lines with varied thickness, "
    "simple flat frontal architectural silhouettes, selective hand-colored two-ink "
    "fills and open interiors, sparse local texture, varied people/plants/animals "
    "and integrated upright horizontal non-title hand lettering fitted into gaps; "
    "rich but non-overlapping composition, no perspective or shading"
)

EXCLUDE = [
    "unapproved buildings or text", "signage", "logos", "watermarks", "signatures",
    "borders", "photorealism", "3D perspective", "cast shadows", "gradients",
    "third ink", "uniform vector strokes", "detailed architecture",
    "overlapping elements", "dark lettering backgrounds",
    "italic or rotated non-title lettering", "diagonal or curved label baselines",
    "repeated or mirrored human templates",
]


class Refusal(Exception):
    pass


def ink(c: dict) -> str:
    return f"{c['name']} ({c['hex']})"


def check(s: dict, draft: bool) -> list[str]:
    """Return warnings; raise Refusal for hard failures."""
    warnings, errors = [], []

    missing = [g for g in GATES if not s.get("approvals", {}).get(g)]
    if missing and not draft:
        errors.append("gates not approved: " + ", ".join(missing))
    elif missing:
        warnings.append("DRAFT: unapproved gates -> " + ", ".join(missing))

    pal = s["palette"]
    inks = [k for k in ("primary", "secondary") if pal.get(k)]
    if pal.get("extra_inks"):
        errors.append("palette lists extra inks; the house rule is two, max")
    if not inks:
        errors.append("palette has no primary ink")

    heroes = [l for l in s["landmarks"] if l.get("role") == "hero"]
    if not 1 <= len(heroes) <= 2:
        errors.append(f"need 1-2 hero landmarks, found {len(heroes)}")
    for l in s["landmarks"]:
        if not l.get("descriptor"):
            errors.append(f"landmark '{l['name']}' has no visual descriptor")
        if l.get("status") != "confirmed":
            warnings.append(f"landmark '{l['name']}' is not marked confirmed")
    n = len(s["landmarks"])
    if n > 12:
        errors.append(f"{n} landmarks: over the capacity table's ceiling of 12")
    elif n > 6 and s["brief"].get("route") == "connected_tool":
        warnings.append(f"{n} named landmarks in one pass: consider modular generation")

    roster = s.get("people", {}).get("roster", [])
    twins = [k for k, v in Counter((p["activity"].lower(), p["pose"].lower())
                                   for p in roster).items() if v > 1]
    if twins:
        errors.append("clone alert in people roster: " +
                      "; ".join(f"{a} / {p}" for a, p in twins))

    for item in s.get("ip_checks", []):
        if not item.get("confirmed_by_user"):
            warnings.append(f"IP check open: {item['item']}")

    if errors:
        raise Refusal("\n  - ".join(["No prompt for you:"] + errors))
    return warnings


def core_brief(s: dict) -> str:
    b, c, pal = s["brief"], s["canvas"], s["palette"]
    comp, let = s["composition"], s["lettering"]
    heroes = [l for l in s["landmarks"] if l.get("role") == "hero"]
    support = [l for l in s["landmarks"] if l.get("role") != "hero"]

    def lm(l):
        return f"{l['name']}: {l['descriptor']}; {l.get('position', 'per wireframe')}"

    if let["method"] == "post_typeset":
        lettering = ("No text in the generated art; leave these zones empty for "
                     "typesetting: " + ", ".join(let.get("zones", ["title zone"])) + ".")
    else:
        words = [f'title "{let["title"]}"']
        if let.get("subtitle"):
            words.append(f'subtitle "{let["subtitle"]}"')
        words += [f'"{x}"' for x in let.get("labels", [])]
        lettering = (f"Exact text only, in {let['language']}: " + ", ".join(words) +
                     ". Preserve the city title as the main hierarchy. All non-title "
                     "lettering upright, non-italic, horizontal (0-degree rotation), "
                     "varied size and weight, fitted into gaps, directly on the "
                     "background with no label blocks.")

    second = (f" and secondary {ink(pal['secondary'])} ~{pal['ink_ratio'][1]}%"
              if pal.get("secondary") else "")
    people = "; ".join(f"{p['activity']} ({p['pose']}, {p.get('zone', 'free zone')})"
                       for p in s.get("people", {}).get("roster", []))
    lines = [
        f"Create an ORIGINAL place-based souvenir illustration of {b['place']} "
        f"({b['scope'].replace('_', ' ')}).",
        f"OUTPUT: {c['ratio']} {c['orientation']}; target {c['target_px']}; background "
        f"{c['background']}; keep all artwork inside a {c['safe_margin']} margin.",
        "HERO: " + " | ".join(lm(h) for h in heroes) + "; largest elements.",
        "SUPPORTING LANDMARKS: " + " | ".join(lm(l) for l in support) + ".",
        "SMALL MOTIFS: " + ", ".join(m["name"] for m in s.get("motifs", [])) + ".",
        "SEMANTIC FILLERS: " + ", ".join(comp.get("fillers", [])) +
        "; light decorative marks only as secondary filler.",
        f"HUMAN FIGURES: {people}. Every person has a distinct pose, activity, "
        "silhouette and clothing; no duplicated, mirrored or near-identical people.",
        f"COMPOSITION: {comp['layout'].replace('_', ' ')}, {comp['density']}/100 visual "
        "richness; four-scale hierarchy (hero, supporting, miniature motifs, "
        "micro-fillers); balanced across the canvas; no overlapping silhouettes or lettering.",
        f"STYLE: {STYLE_CLAUSE}.",
        f"PALETTE: only primary {ink(pal['primary'])} ~{pal['ink_ratio'][0]}%{second} of "
        f"colored marks; background {c['background']} excluded. Primary for outlines and "
        "most lettering. No third ink. Selective flat hand-colored fills, open interiors.",
        f"LETTERING: {lettering}",
        "EXCLUDE: " + ", ".join(EXCLUDE) + ".",
        "OUTPUT RULE: ONE complete independent poster per image; never a grid of variants.",
    ]
    return "\n".join(lines)


def adapt(s: dict, core: str, adapter: str) -> str:
    if adapter == "natural":
        return core
    c, pal = s["canvas"], s["palette"]
    names = ", ".join(l["name"] for l in s["landmarks"])
    inks = pal["primary"]["name"] + (f" and {pal['secondary']['name']}" if pal.get("secondary") else "")
    short = (f"original hand-drawn souvenir poster of {s['brief']['place']}, "
             f"flat frontal landmark illustrations ({names}), expressive ink linework, "
             f"two-ink palette {inks} on {c['background']}, small varied people, plants "
             "and animals filling gaps, modular mosaic layout, matte print look")
    if adapter == "midjourney":
        ar = c["ratio"].replace(" ", "")
        return f"{short} --ar {ar} --style raw --no " + ", ".join(EXCLUDE[:12])
    if adapter == "sd":
        return f"POSITIVE:\n{short}\n\nNEGATIVE:\n" + ", ".join(EXCLUDE)
    raise SystemExit(f"unknown adapter {adapter!r}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Compile an approved design state into a prompt.")
    p.add_argument("state", type=Path)
    p.add_argument("--adapter", choices=["natural", "midjourney", "sd"], default="natural")
    p.add_argument("--draft", action="store_true",
                   help="compile even if gates are open (adds a DRAFT banner)")
    a = p.parse_args(argv)

    s = yaml.safe_load(a.state.read_text(encoding="utf-8"))["state"]
    try:
        warnings = check(s, a.draft)
    except Refusal as e:
        print(e, file=sys.stderr)
        return 2
    for w in warnings:
        print(f"# warning: {w}", file=sys.stderr)
    out = adapt(s, core_brief(s), a.adapter)
    if a.draft and any(w.startswith("DRAFT") for w in warnings):
        out = "### DRAFT - NOT APPROVED, DO NOT RENDER ###\n" + out
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
