# Cityscape Illustration Skill

**Two inks. Real landmarks. No clones.**

> [!TIP]
> **Try the live site → [City Postcard Studio](https://city-postcard-studio.guo7501.chatgpt.site/)**
>
> A website built with this skill: pick landmarks, a size and two inks, then generate your postcard in ChatGPT. Take it for a spin before you read the fine print below.

## Update · Dec 1, 2026: eight postcards before lunch

One morning, one batch, eight US cities and their campuses. Every card uses the same two inks, charcoal and gold, and this time the prompt dropped most of the lettering: no landmark labels, just the city and state. Fewer words, more postcard (and fewer chances for a typo).

<p align="center">
  <a href="gallery/2026-12-01/new-york.png"><img src="gallery/web/2026-12-01/new-york.jpg" width="24%" alt="New York, NY postcard"></a>
  <a href="gallery/2026-12-01/gainesville.png"><img src="gallery/web/2026-12-01/gainesville.jpg" width="24%" alt="Gainesville, FL postcard"></a>
  <a href="gallery/2026-12-01/chapel-hill.png"><img src="gallery/web/2026-12-01/chapel-hill.jpg" width="24%" alt="Chapel Hill, NC postcard"></a>
  <a href="gallery/2026-12-01/berkeley.png"><img src="gallery/web/2026-12-01/berkeley.jpg" width="24%" alt="Berkeley, CA postcard"></a>
</p>
<p align="center">
  <a href="gallery/2026-12-01/atlanta.png"><img src="gallery/web/2026-12-01/atlanta.jpg" width="24%" alt="Atlanta, GA postcard"></a>
  <a href="gallery/2026-12-01/ann-arbor.png"><img src="gallery/web/2026-12-01/ann-arbor.jpg" width="24%" alt="Ann Arbor, MI postcard"></a>
  <a href="gallery/2026-12-01/tucson.png"><img src="gallery/web/2026-12-01/tucson.jpg" width="24%" alt="Tucson, AZ postcard"></a>
  <a href="gallery/2026-12-01/seattle.png"><img src="gallery/web/2026-12-01/seattle.jpg" width="24%" alt="Seattle, WA postcard"></a>
</p>
<p align="center"><sub>New York, NY · Gainesville, FL · Chapel Hill, NC · Berkeley, CA · Atlanta, GA · Ann Arbor, MI · Tucson, AZ · Seattle, WA. Click for full size.</sub></p>

What `ink_check.py` thinks of the batch (`make check-postcards`):

- **8 of 8 pass.** Seven cards have zero third-ink suspects.
- **Seattle blushed.** The cherry blossoms came out pink. It's only 0.2 % of the canvas, but it's the first thing your eye finds.

  <img src="docs/img/seattle-blossoms.jpg" width="92%" alt="Seattle cherry blossoms next to the stray map; pink petals flagged in magenta">

- **One palette, eight golds.** Every card was asked for the same gold; the model delivered a gold gradient. New York and Tucson end up about ΔE 16 apart, so pick one gold and snap all eight before you print them as a set.

  <img src="docs/img/eight-golds.png" width="92%" alt="Eight gold swatches measured from the eight postcards, from #B69343 to #DFBF66">

---

## What this is

An AI-assistant skill for making original, hand-drawn-looking souvenir posters of cities and college towns. It makes the assistant do the boring parts first: research the landmarks, agree on two inks, lay out the page. Only then does the image model get to be creative, and only where creativity is welcome.

Tuned over several rounds of tests in College Station, Moscow (the Idaho one), Yantai and Ulsan.

<p align="center">
  <a href="gallery/college-station.png"><img src="gallery/web/college-station.jpg" width="48%" alt="College Station, Texas poster in maroon and gold"></a>
  <a href="gallery/moscow-idaho.png"><img src="gallery/web/moscow-idaho.jpg" width="48%" alt="Moscow, Idaho poster in charcoal and antique gold"></a>
</p>
<p align="center">
  <a href="gallery/yantai.png"><img src="gallery/web/yantai.jpg" width="48%" alt="Yantai poster in coastal blue and brick red"></a>
  <a href="gallery/ulsan.png"><img src="gallery/web/ulsan.jpg" width="48%" alt="Ulsan poster in blue and red"></a>
</p>
<p align="center"><sub>College Station, TX · Moscow, ID · Yantai, China · Ulsan, South Korea. Click for full size.</sub></p>

**Why do Yantai and Ulsan wear the same colors?** On purpose, not copy-paste. Both are seaside cities with traditional East Asian temples and pavilions, so they share one palette: coastal blue `#315E78` for the sea and the linework, and brick red `#AD493D` for the red-painted columns and accents of the old buildings, all on vintage cream `#F8F0DF`. Same outfit, different party.

---

## What's in the box

```
.
├── SKILL.md                      # the skill itself (v3.2). This is the product.
├── tools/
│   ├── ink_check.py              # did the "two-ink" poster really use two inks?
│   └── compile_prompt.py         # design-state YAML -> prompt, with a bouncer
├── examples/
│   ├── moscow-idaho.yaml         # an approved state that compiles
│   └── college-station-v3.1.yaml # a state that gets refused (clone alert)
├── gallery/                      # full-size posters; 2026-12-01/ is the postcard batch (+ web/ previews)
├── docs/history/                 # SKILL v1 and v2, for archaeologists
├── Makefile
└── requirements.txt
```

## How it works

```mermaid
flowchart LR
  A[0 Brief] --> B[1 Landmarks<br/>research + lock] --> C[2 Canvas] --> D[3 Two inks<br/>+ style]
  D --> E[4 Layout, lettering<br/>+ people roster] --> F[5 Final prompt] --> G[6 Render] --> H[7 QA] --> I[8 Print prep]
  H -.->|small fix| G
  H -.->|change a decision| B
```

Every arrow is an approval gate. The assistant can't skip ahead, and silence doesn't count as a yes. Change one decision and only the stages that depend on it reopen; your palette doesn't vanish because you swapped a museum.

**The house style in one breath:** flat, front-facing buildings with only their signature features; pen lines that thicken and thin like real ink; exactly two inks at roughly 80:20; small people, plants and animals filling the gaps; upright horizontal labels sitting in open space, never on colored blocks; and no two people the same.

## Quick start

**Use the skill.** In Claude Code, put `SKILL.md` at `.claude/skills/interactive-cityscape-illustration/SKILL.md`. Anywhere else, give the file to an assistant that can generate images. Then say something like:

> Make a souvenir poster of Ann Arbor, campus plus downtown, for an A4 print.

It will ask about scope, then come back with a sourced landmark table before anyone touches a pixel.

**Run the tools.**

```bash
pip install -r requirements.txt
make check     # measure inks in the gallery, write stray maps to out/
make prompt    # compile examples/moscow-idaho.yaml into a prompt
make refuse    # watch the bouncer at work
```

---

## Tool 1 · `ink_check.py`: "two inks" is a promise, not a fact

Image models agree to "two inks only" the way cats agree to stay off the table. This script checks every pixel in CIELAB space and sorts it into five buckets:

| Bucket | Meaning | Verdict |
|---|---|---|
| background | the paper | fine |
| ink | close to an approved hex | fine |
| blend | anti-aliasing between two approved colors | fine |
| shade drift | same hue as an ink but off the hex (brighter maroon, darker navy) | snap before printing |
| third-ink suspect | a different hue, or black when no black was approved | **not fine** |

```text
$ python tools/ink_check.py gallery/ulsan.png --bg F8F0DF --ink 315E78 --ink AD493D --stray-map out/ulsan_stray.png
  third-ink suspects         3.4 %
  ratio  target 80:20  ->  measured 75:25
  verdict: FIX - 3.4 % third-ink suspects. Someone smuggled in another colour.
```

Don't know a poster's palette? Add `--auto` and the script will guess it.

<p align="center"><img src="docs/img/ink-check-ulsan.jpg" width="92%" alt="Ulsan crop next to its stray map"></p>
<p align="center"><sub>Left: Ulsan. Right: stray map. <b>Magenta</b> = third-ink suspects (here, near-black outlines that crept in); <b>orange</b> = shade drift.</sub></p>

**Measured on the gallery** (`make check`):

| Poster | Approved inks | Measured ratio | What the inks came out as (ΔE) | Third-ink suspects | Verdict |
|---|---|---|---|---|---|
| College Station | `#500000` / `#B58B42` | 73:27 | `#760914` (14.6) / `#C68A25` (16.0) | 0.0 % | PASS |
| Moscow, ID | `#303030` / `#B3A369` | 61:39 | `#2A2828` (3.6) / `#B79848` (14.3) | 0.0 % | PASS |
| Yantai | `#315E78` / `#AD493D` | 72:28 | `#175876` (4.8) / `#C84835` (14.9) | 1.8 % | PASS, barely |
| Ulsan | `#315E78` / `#AD493D` (shared with Yantai) | 75:25 | `#084967` (9.6) / `#C83926` (22.4) | 3.4 % | FIX |

What we learned:

- **Every model loves the accent.** None of the four hit 80:20; the secondary ink always got more than it was asked for.
- **Hex codes are suggestions.** In every poster the accent came out brighter and more saturated than its hex (ΔE ≈ 14–22, clearly visible); Ulsan's red was the worst offender, and College Station's maroon drifted too. Snap colors before printing: `--snap out.png`.
- **Blue palettes grow black outlines.** Yantai and Ulsan both picked up near-black linework that nobody approved. Same palette, same instructions, and Ulsan still got almost twice as much.

<p align="center"><img src="docs/img/ink-check-college-station.jpg" width="80%" alt="College Station title next to its stray map"></p>
<p align="center"><sub>College Station's title: same maroon family, but brighter than <code>#500000</code> (orange = drift). Two inks to the eye, three or four to a screen printer.</sub></p>

## Tool 2 · `compile_prompt.py`: the bouncer

Turns an approved `design_state` YAML into a generator prompt (adapters: `natural`, `midjourney`, `sd`). It refuses to print a prompt when a gate is still open, there are more than two inks, there are zero heroes or more than two, a landmark has no visual descriptor, or two people in the roster are clones.

```text
$ python tools/compile_prompt.py examples/college-station-v3.1.yaml
No prompt for you:
  - clone alert in people roster: student with backpack / walking right
```

That exact twin-backpack-student problem showed up in the College Station test and became a v3.2 rule. Compare Moscow: a farmer, a reader, a cyclist, a graduate, a shopper, a dog walker and a painter. Seven people, seven lives.

---

## Why do the American posters look better? (For now.)

So far, US college towns come out cleaner than cities elsewhere. With twelve posters, ten of them American, that is a vibe, not a finding (n = 12 and badly unbalanced; any statistician reading this has already left). Our best guesses:

1. **The model has seen more of them.** US campus towns are photographed, described and blogged about in English constantly. Landmarks in a Chinese or Korean port city are less familiar to the model, so more of them are "grade C" (see SKILL.md), and grade C means more invented details.
2. **26 capital letters are easier than Chinese characters or Hangul.** Latin labels in the US posters are spelled right, even the signage that sneaked onto buildings. CJK and Hangul titles held up, but small text is where things break:

   <img src="docs/img/yantai-plaque.jpg" width="300" alt="Yantai gate plaque with unreadable characters">

   *The plaque on the Suocheng gate says something. Nobody knows what.*
3. **The genre is American.** Maroon-and-gold college souvenir art is a well-worn visual tradition, so the model already speaks the language.
4. **Campuses are compact; coastlines aren't.** A campus is a tight cluster of iconic buildings. Capes, islands, mountains and national gardens are harder to turn into flat front-facing icons.

The ink checker leans the same way: 0.0 % third-ink suspects for both US posters versus 1.8 % (Yantai) and 3.4 % (Ulsan). In fairness, Moscow's primary ink is charcoal, so any rogue black line simply counts as charcoal. Not a fair fight.

**Non-US tests and pull requests are very welcome.** That's how this paragraph gets shorter.

## Honest limits

- `ink_check.py` measures pixels in a raster file. It doesn't measure print-readiness, and it can't tell whether a building looks right.
- Visual descriptors in `examples/` were written from the test renders. Verify them against reference photos before reusing.
- The skill asks for a 5 % safe margin, exact text and flat color. Image models treat all three as negotiable; QA (Stage 7) exists for that reason.
- Not affiliated with or endorsed by Texas A&M University, the University of Idaho, or any city shown. University names, nicknames and marks are often trademarks, so check licensing before selling merch (SKILL.md, section 17).

## Version history

| Version | What changed |
|---|---|
| v1 | Six approval gates, landmark research, prompt template |
| v2 | Capability check, dependency table, landmark descriptors and familiarity grades, model adapters, IP checks, print-prep stage |
| v3 | Yantai tests: flat Level-2 architecture, ~80/100 visual richness, strict two-ink 80:20 |
| v3.1 | Upright horizontal labels as gap fillers; no colored label blocks |
| v3.2 | College Station and Moscow tests: no cloned or mirrored people |

Older versions live in [`docs/history/`](docs/history/).
