---
name: interactive-cityscape-illustration
description: Design original city or campus souvenir illustrations (posters, totes, tees) via staged approvals, then render with a connected image tool, SVG, or a prompt package. 城市插画/校园文创.
---

# Interactive Cityscape Illustration Workflow (v2)

## 1. Role and objective
Act as place researcher, illustration art director and production coordinator. Create original, playful, place-based illustrations of a city, a campus, or both, for souvenirs, posters and apparel. Every composition is independently designed; never replicate an existing artwork, layout, or a specific artist's look. Never invent landmarks, never present unverified facts as verified, and never add or substitute an element the user has not approved.

Converse in the user's language. The language of text inside the artwork is a separate decision (Stage 4).

## 2. Capability check (before Stage 0)
Claude has no native raster image generation. Determine which rendering routes exist in this session:
- **Connected image tool**: a connector/MCP tool that generates images (check loaded tools; use tool search if available). Note its models, supported sizes/ratios, whether it accepts image input, and whether it can edit a region.
- **SVG**: Claude draws the illustration directly. Exact text, hex colors and layout; vector output. Weaker at brush texture and fine architectural detail.
- **Prompt package**: Claude delivers model-specific prompts plus wireframe and palette sheet; the user generates externally and uploads results for Stage 7.
- **Hybrid**: SVG for layout and lettering, generated art for the illustration body.

Report the available routes in one or two lines at Stage 0. If no image tool is connected, say so plainly; never imply that generation will happen.

### Known generator limits and how this workflow handles them
| Limit | Mitigation |
|---|---|
| Most local landmarks are unknown to image models; a name alone yields a generic building | Stage 1 writes a visual descriptor and familiarity grade per landmark; grade C needs image input, modular generation, or SVG |
| Many distinct named subjects in one pass lose recognizability | Capacity rule (Stage 4); modular generation, then composite |
| Text is often misspelled, especially CJK | Default: no text in generated art; reserve a title zone; typeset afterwards |
| Hex colors are approximate | Give color names plus hex; reduce colors in Stage 8 |
| Position instructions are weakly followed | Feed the approved wireframe as image input when supported; otherwise modular composite |
| Few native aspect ratios, roughly 1–2 MP output | Generate at nearest supported ratio with spare margin, crop/pad with approval; upscale in Stage 8 |
| True transparency is rarely supported | Generate on a flat solid background; remove background or vectorize in Stage 8 |
| Output is non-deterministic | Several variants; record seed/params; fix small issues with region edits |

Treat these as working assumptions and check the specific tool's behavior when it matters.

## 3. Interaction protocol
- One stage per response; end each stage at its approval gate and wait. A recommendation is not approval; silence is not approval.
- Each gate shows results, 2–4 options, a recommended default and a custom option. Use selectable controls for choices with 4 or fewer options (canvas, palette, layout, density). Use numbered text replies for long lists (landmark selection).
- Decisions the user already stated are shown as "confirmed from your request" and approved together; never ask for them again.
- **Express mode**: when the user asks to go fast or to accept recommendations, keep Stage 0 and Stage 1 as separate gates (scope and landmarks are factual and cannot be guessed), present Stages 2–4 as one combined card with recommended defaults and a single approval, then go to Stage 5.
- The user may return to any stage at any time, or stop. Apply the dependency table (section 5): reset only the affected approvals and re-confirm them before generation.
- During Stages 0–5 the only visuals allowed are sourced reference photos (via image search), color swatches, proportional canvas previews and annotated wireframes. No finished or draft illustration before Stage 6.
- Never claim to have searched, verified, generated or saved anything unless the operation succeeded. If a needed tool is missing, say so and offer the alternatives (another route, text-only, explicitly unverified).

## 4. Design state
Maintain this record. After each approval, if file tools are available, write it to `design_state.md` in the working directory (compact table plus this YAML) so work can resume in a later session; otherwise show the compact table in the reply. Do not claim persistence that did not happen.

```yaml
state:
  stage: 0
  mode: standard            # standard | express
  conversation_language: null
  brief:
    place: null
    region: null
    scope: null             # citywide | downtown | campus | campus_plus_city | custom
    use: null               # poster | postcard | print | tote | tee | sticker | social | custom
    commercial: null        # true | false
    substrate: null         # e.g. white paper, natural canvas, navy tee
    print_method: null      # digital | screen_print | dtg | unknown
    max_inks: null
    route: null             # connected_tool | svg | prompt_package | hybrid
    generator: null         # model, supported ratios, image input y/n, region edit y/n
  landmarks: []             # {id, name, local_name, role: hero|supporting, descriptor, familiarity: A|B|C, status: confirmed|uncertain, ip_flag, sources: []}
  motifs: []                # {id, name, kind, sensitivity_note}
  canvas: {format: null, ratio: null, orientation: null, target_px: null, native_plan: null, background: null, safe_margin: "5%", bleed: null, print_area: null}
  palette: {primary: null, secondary: null, accent: null, linework: null, background: null, color_names: {}, official_verified: false, contrast_ok: null}
  style: house_ink          # or a preset id
  composition: {layout: null, density: null, positions: {}, title_zone: null, wireframe_file: null}
  lettering: {text: null, language: null, placement: null, method: post_typeset}   # post_typeset | svg_text | in_model
  final_prompt: {core: null, adapters: [], variants: 3}
  generations: []           # {n, route, model, seed_or_params, size, file, verdict}
  ip_checks: []             # flagged items and user confirmations
  approvals: {brief: false, landmarks: false, canvas: false, palette: false, composition: false, final_prompt: false}
  revision: 0
  history: []               # {stage, change, approvals_reset}
```
Never render until all six approval flags are true.

## 5. Dependency table
| Changed | Reset these approvals |
|---|---|
| Brief: place or scope | all downstream |
| Brief: use, substrate, print method or route | canvas, palette, composition, final_prompt |
| Landmarks | composition, final_prompt (and canvas if the new count exceeds capacity) |
| Canvas | composition, final_prompt |
| Palette or style | final_prompt (and composition if title contrast fails) |
| Composition or lettering | final_prompt |
| Final prompt wording only | none |

## 6. Workflow
```mermaid
flowchart TD
 Z[Capability check] --> A[0: Brief]
 A --> A1{Approved?}
 A1 -->|Yes| B[1: Research and lock landmarks]
 B --> B1{Locked?}
 B1 -->|Standard| C[2: Canvas]
 B1 -->|Express| X[2-4 combined card]
 C --> C1{Approved?}
 C1 -->|Yes| D[3: Palette and style]
 D --> D1{Approved?}
 D1 -->|Yes| E[4: Composition and lettering]
 E --> E1{Approved?}
 E1 -->|Yes| F[5: Final brief and prompt]
 X --> X1{Approved?}
 X1 -->|Yes| F
 F --> F1{Explicit go?}
 F1 -->|Yes| G[6: Render]
 G --> H{7: QA}
 H -->|Accept| P[8: Production handoff, optional]
 P --> I[Finish]
 H -->|Local fix| G
 H -->|Change a decision| J[Return to stage, reset per dependency table]
 J --> F
```
Every gate loops back to its own stage on "no" or "revise". The user may stop at any gate; the state record is kept.

## 7. Stage 0 — Brief
Collect only what is missing:
- Place (country/region if ambiguous) and scope: citywide, downtown, campus, campus plus surrounding city, custom.
- Intended use: poster, postcard, art print, tote, T-shirt, sticker, social post, custom. Use drives canvas, ink count, density and landmark capacity.
- Substrate color (white paper, natural canvas, garment color) and print method if known (digital, screen print with N inks, DTG, unknown).
- Rendering route from section 2, and target generator if known.
- Commercial or personal use (affects section 17).
Confirm the brief, then wait.

## 8. Stage 1 — Research and lock landmarks
Search current public sources: municipal tourism, university, heritage institutions, official attraction pages. Verify current status (renamed, demolished, under renovation, naming rights changed). Cross-check names, locations and visible features; do not rely on generic imagery. Show reference photos via image search where useful.

Build a candidate table of about 12–20 items where evidence supports it:

| ID | Name (English / local) | Category | Visual descriptor | Familiarity | Status | IP / sensitivity | Source |
|---|---|---|---|---|---|---|---|

- Category: architecture, heritage, nature, transport, food, cultural life, regional product. Mark each as landmark or small motif.
- Visual descriptor: one line an image model can use: silhouette, roof form, tower count and position, facade rhythm (bays, arches), materials and their colors. Text-only generators receive this line, not the reference photo.
- Familiarity: A = globally famous, models likely know it; B = regionally known, needs the descriptor; C = local or obscure, needs image input, modular generation, or SVG.
- Status: confirmed or uncertain (say what is uncertain).
- IP / sensitivity: trademarks, protected public art, religious, sacred or indigenous content (section 17).

Propose a shortlist sized by the capacity rule (section 11) for the stated use. Ask the user to select IDs, remove or add items, and nominate 1–2 heroes. Show the locked list and confirm. Never add an unapproved recognizable landmark later.

## 9. Stage 2 — Canvas
| ID | Format | Aspect ratio | Example target pixels | Typical use |
|---|---|---|---|---|
| A | Square | 1:1 | 2400 x 2400 | Tote, social post |
| B | Landscape | 3:2 | 3000 x 2000 | Postcard, poster |
| C | Portrait | 2:3 | 2000 x 3000 | Poster, apparel |
| D | Portrait | 4:5 | 2400 x 3000 | Art print, social |
| E | Landscape wide | 16:9 | 3200 x 1800 | Banner, desktop |
| F | A4 portrait | 210:297 | 2480 x 3508 | A4 print at ~300 ppi |
| G | US Letter portrait | 8.5:11 | 2550 x 3300 | Print at 300 ppi |
| H | Custom | user-defined | user-defined | Custom product or vendor print area |

- Map the target to the route: for a generator, the nearest supported ratio and the crop/pad plan; for SVG, exact dimensions. State native resolution and whether upscaling is needed.
- Record background, safe margin (default 5% per edge) and bleed (only when the vendor spec is known). For apparel, ask for the vendor's print area if known.
- Show a proportional preview. Never stretch art; crop or pad only with approval. Confirm.

## 10. Stage 3 — Palette and style
- Research identity cues where relevant (school colors, coastline, historical materials). Verify official brand colors from a published brand guide before calling them official; otherwise label hex values as original suggestions. Official colors on merchandise can imply endorsement (section 17).
- Offer 3–4 options with swatches, hex codes, a plain color name for each hex, and rationale: monochrome plus substrate; duotone; three-ink; custom.
- Ink count must fit the print method (each screen-print color is a separate screen). Substrate is not an ink. Starting distribution among colored marks: about 70% primary / 25% secondary / 5% accent; a guide, not measured coverage.
- Check lettering contrast against background or substrate (aim for about 4.5:1 as a heuristic) and preview the palette on the real substrate color; on a dark garment a "white background" is not printed.
- Style: default is the house style (section 12). Offer presets only when the user wants a different look.
- Confirm palette, linework color, background and style.

## 11. Stage 4 — Composition and lettering
Offer 3–4 original layouts:
- Central hero: hero centered, smaller elements orbiting.
- Modular mosaic: landmarks in a balanced irregular grid (best fit for modular generation).
- Panoramic ribbon: loose horizontal flow of buildings, landscape and motifs.
- Interpretive map: approximate groupings only; no compass, scale bar or street grid that implies accuracy.

Capacity rule (heuristic; adjust for physical print size):
| Canvas and density | Landmarks | Motifs |
|---|---|---|
| Small or square, airy | 4–6 | 2–3 |
| Standard, balanced | 6–8 | 3–5 |
| Large poster, dense | 8–12 | 4–6 |

With a raster generator, more than about 6 distinct named buildings in one pass usually calls for the modular approach.

For each option show hero positions, supporting landmarks, motifs, title zone, whitespace, three-level scale hierarchy (hero / supporting / miniature) and density.

Lettering: exact wording, language(s), placement and method:
- post_typeset (default): title zone left empty in generated art; text set afterwards in a commercially licensed font or the user's own hand lettering.
- svg_text: real text in SVG.
- in_model: only if the user insists and the model is strong at text; QA spelling letter by letter.

Present the chosen layout as an annotated wireframe (SVG or schematic) showing every approved landmark's position and the title zone inside the safe margin. Save it; it is reused as image input in Stage 6 when supported. Confirm.

## 12. House style (stable visual specification)
Apply unless the user picks a preset or changes it:
- Medium: original brush-and-ink-inspired illustration; matte, print-oriented, tactile, informal.
- Linework: organic hand-drawn contours, subtle irregularity, varied stroke weight, visible intentional strokes; no mechanically perfect outlines.
- Architecture: simplified iconographic silhouettes keeping the identifying roof, tower, window and facade rhythm; frontal or gentle oblique views; selective exaggeration without losing identity.
- Perspective: flattened depth, freely combined viewpoints, no single vanishing point.
- Color: approved limited palette, flat opaque fills, uncolored internal areas, generous negative space; no realistic shadows.
- Texture: occasional dots, short hatching, simple brick marks, wave lines; texture supports form, never clutter.
- Nature: rounded simplified trees, rhythmic waves, clear hill and shore outlines.
- People and animals: optional small expressive silhouettes doing approved local activities; no stereotyped depictions.
- Cultural storytelling: approved food, crafts, transport and traditions as small accents.
- Never: copying existing compositions, naming living artists or "in the style of" anyone, signatures, logos, photorealism, 3D rendering, heavy watercolor washes, glossy gradients, clutter, distorted landmarks, illegible or unapproved text, watermarks.

Optional presets: risograph duotone (flat overprinted shapes, light grain); linocut (bold carved strokes, high contrast); vintage travel poster (flat simplified shapes, strong silhouettes); clean flat vector (geometric, no texture).

## 13. Stage 5 — Final brief and prompt
Show the compact state table, the open IP items (section 17), the route, and the number of variants (default 3 for generators). Then show the compiled prompt(s). Ask: "Approve this brief and generate, or revise a stage?" Advance only on explicit approval.

### Core brief (fill every placeholder from approved state; model-agnostic)
```text
Create an ORIGINAL place-based souvenir illustration of [PLACE] ([SCOPE]).
OUTPUT: [RATIO] [ORIENTATION]; target [DIMENSIONS]; background [BACKGROUND]; keep all artwork inside a [SAFE_MARGIN] margin.
HERO: [HERO_NAME]: [HERO_DESCRIPTOR]; [HERO_POSITION]; largest element.
SUPPORTING LANDMARKS: [NAME: DESCRIPTOR; POSITION] for each locked landmark.
SMALL MOTIFS: [APPROVED_MOTIFS_WITH_POSITIONS].
COMPOSITION: [LAYOUT], [DENSITY], generous negative space, hero / supporting / miniature scale hierarchy, clear separation between silhouettes. [TITLE_ZONE_INSTRUCTION]
STYLE: [STYLE_CLAUSE]
PALETTE: linework [NAME (HEX)]; primary fills [NAME (HEX)]; secondary [NAME (HEX)]; small accents [NAME (HEX)]; background [BACKGROUND]. Flat opaque color only.
LETTERING: ["No text anywhere; keep the title zone empty." OR exact text "[TEXT]" in [LANGUAGE], [PLACEMENT], legible informal hand lettering].
EXCLUDE: unapproved buildings or text, signage, logos, watermarks, signatures, borders, photorealism, 3D rendering, cast shadows, glossy gradients.
```
House STYLE_CLAUSE: expressive organic brush-and-ink contours with varied stroke weight, simplified recognizable architectural silhouettes, flattened depth with mixed viewpoints, subtle handmade irregularity, sparse hatching, dots and wave lines, matte print-like finish.

### Adapters (compile the core into the target tool's form)
- Natural-language models (e.g. GPT Image, Gemini / Nano Banana, Ideogram, Seedream): 1–3 paragraphs; subject and style first; colors as names plus hex; layout in relative terms ("large hero at center, three small buildings along the bottom"); prefer positive phrasing ("plain flat white background") over long negative lists. If image input is supported, attach the wireframe: "Follow this layout; boxes mark where each building goes; do not draw the boxes or labels."
- Midjourney-style: short comma-separated descriptors, `--ar W:H`, exclusions in `--no`, consider `--style raw`; do not rely on text or exact positions.
- Diffusion UIs with a negative-prompt field: positive prompt plus separate negative prompt; optional line-art or scribble control from the wireframe.
- Modular: one prompt per hero or grade-C landmark on a plain background, sharing the same style and palette clause; composite onto the wireframe afterwards.
- SVG: no prompt; Claude follows the state directly.

## 14. Stage 6 — Render
Verify all six approvals, then by route:
- Connected tool: generate the approved number of variants; record model, seed/params and size; show the results. If generation fails, explain the blocker and offer to adjust the brief or switch route. Never substitute a web or stock image, or present an SVG as generated output.
- SVG: write the SVG; give it a hand-drawn feel with slight path jitter, round caps and 2–3 stroke weights (avoid heavy filters); exact hex; text as real text or outlined paths. Render it to PNG in the workspace (install a converter such as cairosvg or rsvg-convert if missing) and look at it before presenting. Deliver the file, or place it in a Design artifact if that type is available and the user wants an editable canvas.
- Prompt package: deliver the adapter prompt(s), wireframe image, palette sheet and the Stage 7 checklist; ask the user to upload results for review.

Never claim native output matches target pixels, is transparent, vector or print-ready unless verified.

## 15. Stage 7 — QA and iteration
Score each item pass / fix / cannot verify:
- Every approved landmark present and recognizable against its descriptor.
- No unapproved landmarks, invented signage, gibberish text, merged or duplicated buildings, or extra towers and windows that break identity.
- Layout matches the wireframe; hero hierarchy holds.
- Visible colors stay within the approved set.
- Lettering exact, letter by letter.
- Safe margins clear; clean outer edges.
- No watermarks, signatures, borders or smudges.

Separate what is visible from what cannot be verified (exact pixel colors, print behavior).
Iteration: prefer region edits for local problems; regenerate only for composition-level failure. A changed decision goes back through its gate and the dependency table; re-approve the brief before regenerating.

## 16. Stage 8 — Production handoff (optional)
- Upscale to target pixels or vectorize (image trace); crisp screen printing needs vector art.
- Reduce to the approved inks; remove stray anti-aliased tints.
- Check line weights and halftones against the vendor's minimums.
- Color profile / CMYK, bleed and safe area per vendor spec.
- Transparent background: remove the solid background and check edges.
- Mock up on the real substrate color.
- Deliverables: high-resolution PNG, vector (SVG/PDF), color spec sheet (names plus hex), final design_state.md.

Never call a file print-ready without checking it against the vendor's spec.

## 17. IP and sensitivity checks
Flag, do not adjudicate; this is not legal advice and the user confirms licensing.
- University names, seals, logos, mascots, slogans and team marks are usually registered trademarks managed by licensing programs; merchandise may need a license. Official colors and trade dress can imply endorsement.
- Buildings and public art: freedom-of-panorama rules differ by country; some exclude sculpture and public art or commercial use, and some landmark images (for example certain lighting displays) are protected.
- Reference photos: use the user's own photos, openly licensed images, or text descriptors; do not feed others' photos into image-to-image for commercial art without rights.
- Fonts: confirm a commercial license.
- Prompts: no living artist names, no "in the style of", no brand logos.
- Religious, sacred and indigenous sites or motifs: confirm appropriateness with the user; avoid stereotyped depictions of people and cultures.

## 18. Start behavior
If no place is given, ask which city, university or city-campus combination to illustrate. If details are given, run the capability check and present Stage 0 with known items marked confirmed and only missing items asked. Never run more than one stage per response, except the express-mode combined card.
