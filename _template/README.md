# Khutba delivery-view template

Copy this folder to `<NN>/` for a new khutba (NN = highest existing number + 1).

1. `index.html`: replace `NN`, `TITLE`, the `Last updated` stamp and every CAPS placeholder. Sections are nested bullets (`ul`, `ul.notes`, `ol.steps`), never prose paragraphs. Re-check the standard blocks against the first tab of `00 Khutba Template` (16:90 English opens "Servants of Allah!").
2. Icon: change `NN` in `icon.html` to the number, screenshot at 512x512 (`icon-512.png`), resize to 180 (`icon-180.png`).
3. Add `manifest.webmanifest` (copy from the newest khutba folder, change name, short_name and start_url).
4. Add the new paths to `PRECACHE` in `/sw.js`, bump `CACHE`, and add a row to the root `index.html`.
5. Run `python3 tools/khutba_measure.py NN/index.html --thread "<through-line words>"`.
6. Run `python3 tools/khutba_lint.py NN/index.html` and fix every ERROR before publishing. Every Qur'an verse and hadith must be a `div.passage` with the Arabic (`p.ar`), the English (`p.quote-en` or `p.en`) and an `a.cite` link that opens in a new tab. No `a.cite.inline` for scripture. Run it with no arguments to check every khutba.

## Look and feel (standard since khutba 15, 2026-11-27)

- Ritual dividers (`First khutba · Opening/Conclusion`, `Second khutba · Opening/Conclusion`, `Concluding duas`) use `div.ritual.marker`: the same dashed box as the jalsa. Keep the `marker` class on all five.
- In the Sections menu, the `First khutba` / `Second khutba` group entries and the `Concluding duas` entry (`a.duas-link`) use the dashed marker style. The jalsa has no menu entry, the khutba group entries carry no "Opening" label, and menu lines are tightly spaced (Omar, 2026-12-18).
- Content sections are a chain of question headings that tell the story on their own (khutba 15: what, why, how in general, how day to day, what this week).

This folder is not precached and not linked from the index.
