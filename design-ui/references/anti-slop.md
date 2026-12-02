# Anti-slop: interfaces that look made, not generated

Goal: every visible choice traces to a decision about this product and its user. Slop is not "made by AI". It is a surface made of defaults nobody chose.

## Contents
1. The rule, and the trap in it
2. The tells and what to do instead
3. Craft details that separate made from generated
4. Audit before hand-off
5. When the user asks for a trope

## 1. The rule, and the trap in it

For each visible choice (layout, color, type, shape, icon, sentence), you can say why this product needs it. If the only reason is "that is what sites look like", it is a default.

The trap: a blacklist becomes the next template. Ban purple gradients and everything turns cream with a serif headline. Ban cards and everything turns brutalist. So this file asks for reasons, not just bans. Avoiding a tell without a replacement decision is still slop.

## 2. The tells and what to do instead

| Area | The tell | Do instead |
|------|----------|------------|
| Layout | Centered hero (headline, subhead, two buttons), then three equal icon cards, then testimonials, then a CTA band. Every section the same width and rhythm. | Start from the core action: put the real thing (the tool, the data, the product) in the first screen. Let each section's structure follow its content: a table, a timeline, a single large figure. Left-align text blocks. |
| Color | Indigo-to-violet-to-pink gradient, glowing blobs, gradient headline text, neon on near-black as the default dark mode, a different accent per section. | One primary from the domain's real colors, neutrals tinted toward it, one accent. A gradient only when it shows something (progress, temperature). |
| Type | One geometric sans at default weights, every heading the same size, a tiny uppercase "eyebrow" above each heading, centered paragraphs. | Two families at most, each with a role. A real scale (ratio 1.2 to 1.333) with weight contrast. Left-aligned body at 45 to 75 characters. One eyebrow on the page, not one per section. |
| Components | Every card the same rounded-2xl with soft shadow and 1px border; an icon in a tinted square on top of each; "New" pill badges; hover-lift on everything; glass blur on things that overlay nothing. | Take radius and depth from DESIGN.md tokens. Use a border or a shadow, not both. Vary the component to the content: a list row, a stat, a table row are not cards. Move things only to show cause and effect. |
| Imagery and icons | Emoji as icons, abstract blobs, generic 3D shapes, an icon beside every bullet. | Draw from the concept's vocabulary (see `concept.md`), use real screenshots or data, or use none. Icons only where they speed up scanning, from one set with one stroke width. |
| Copy | "Welcome to X", "seamless", "elevate", "unlock", "all-in-one platform", "Fast. Simple. Powerful.", invented stats ("10,000+ happy users"), testimonials from stock names, "Something went wrong". | Say what it does in the user's words. Use a number only if it is real. Mark sample content as sample. Errors say what failed and how to fix it. |
| Data | Perfect fake data: John Doe, round numbers, four equal rows. A dashboard of four KPI cards, a line chart, and a table. | Realistic data: long names, zeros, outliers, mixed lengths. A dashboard answers one question the user actually asks, and leads with it. |
| Interaction | `transition: all .3s`, scale on every hover, skeleton loaders everywhere, a toast for every action, `outline: none`. | Name the properties that animate. Feedback sized to the action. Keep the focus ring and style it. |
| Responsive | The desktop layout squeezed into one column with the same padding. | Re-decide hierarchy for the phone: what comes first, what folds away, what becomes a bottom bar. |

## 3. Craft details that separate made from generated

Small, specific, and mostly invisible until missing:

- Numbers in columns use tabular figures (`font-variant-numeric: tabular-nums`) and align right. Money and dates use the user's locale format.
- Headings use `text-wrap: balance`; long text uses `text-wrap: pretty`. No single-word last lines in headings.
- One icon set, one stroke width, optically aligned with the text baseline.
- Empty states say what to do next, in the product's voice, with one action. Errors keep what the user typed.
- Focus, hover, active, and disabled states are all designed, not browser defaults left in.
- Inputs use the right `type`, `inputmode`, and `autocomplete`. The tab order matches reading order.
- Page `title`, `lang`, favicon, `theme-color`, and a real 404 exist. A site without them says "unfinished".
- Selection color, scrollbar, and caret match the palette when the product is branded.
- Images have set dimensions, so the layout does not jump.
- Dark mode, if offered, is its own palette checked for contrast, not inverted colors.

Pick one distinctive decision per screen (a signature part from DESIGN.md) and make it excellent, rather than ten decorations at 60 percent.

## 4. Audit before hand-off

Run these on the rendered result, not just the code.

1. **Swap test.** Replace the product's name and subject. If every decision still holds, go back to `concept.md` step 2.
2. **Read the copy aloud.** Delete every sentence that could sit on any other site. Replace "Welcome to" lines with what the product does.
3. **Squint test.** Blur the screenshot. Is the primary action still the most prominent thing, and is there one focal point?
4. **Count the system.** Distinct border radii (aim for 4 or fewer), font sizes (8 or fewer), shadows (4 or fewer), raw hex colors outside the token block (zero). `scripts/slop_scan.py` in the review-code skill reports the CSS values if it is installed. Otherwise count them yourself:
   `grep -ohE "border-radius:[^;]+" -r src | sort | uniq -c | sort -rn`
5. **Stress the content.** Longest realistic name, zero items, 10,000 items, a language with longer words.
6. **Three widths.** 360, 768, 1280. Does each one look decided, or just reflowed?
7. **Keyboard only.** Reach and operate everything, with a visible focus ring.

Record anything left unchecked and how to check it. Do not claim the design was inspected if you could not render it.

## 5. When the user asks for a trope

If the user wants a purple gradient, a bento grid, or a glass card, do it, and do it well: it is now a decision. Write it in DESIGN.md with their reason, and apply the rest of this file around it. The list above is about unchosen defaults, not forbidden looks.
