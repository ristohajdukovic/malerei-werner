# Malerei der Werner · Claude Code prompts

Work in a copy of the extracted website. Copy this file into the folder that contains `_build/`, `index.html` and `styles.css`. Paste the starter below into Claude Code. If you prefer to work one task at a time, paste the individual numbered blocks. The instructions are in English. Customer-facing copy stays in Austrian German.

**Before meeting Werner** · Run 01–04. They produce a private demonstration with the existing branding, a corrected calculator, a project concept and a preview of an enquiry. No client inbox or project photos are needed. For a visual mockup first, see the optional Claude Design brief after 08.

**After an agreement** · Run 05–07 to prepare the working enquiry form and production build. Use 08 after the actual work, photo selection and approvals. Rerun 07 after 08. None of the prompts authorises deployment.

## Starter

```text
Read Werner-Claude-Code.md in this directory. Implement prompts 01 through 04 in sequence on the existing Malerei der Werner website. Follow the project’s instructions and preserve unrelated work. Inspect actual files before editing. Work locally, keep the original archive intact and show me the finished private demo. Do not send anything, publish the site, register accounts, generate fictional evidence or start prompts 05–08. Keep a short progress log in docs/werner-status.md with changed files, commands, results, open decisions and the next prompt. Fix issues you can reproduce. If a browser or external dependency is missing, finish the independent work and label the unverified parts precisely.
```

## 01 · Make the project safe to demo and easy to rebuild

```text
Work on the extracted Malerei der Werner site. Start by inspecting the project and any existing instructions. Record a baseline. This is a static website generated with Python, CSS and vanilla JavaScript. Keep the existing stack. Do not introduce a framework or change the visual design.

1. Locate _build/build.py, _build/site_src.js, _build/calc_html.py, _build/districts_data.py, _build/services_data.py, styles.css and assets/. The original has 30 HTML files comprising the homepage, 23 district pages, five specialist pages and Impressum. Check the actual counts. Compare the generator to the supplied output before relying on it.
2. The supplied generator writes to /home/claude/site and removes matching district pages there. Replace that path and broad deletion with safe project-relative, isolated builds, for example dist/demo and dist/production. Never delete an arbitrary path or touch the original HTML snapshot. Copy required static assets and CSS. Edit the sources, then regenerate. site.js is generated from _build/site_src.js with an EMAIL replacement. Keep that relationship or replace it with a documented, escaped config injection. Test which Python version builds successfully.
3. Default to private demo mode. Use a small “Entwurf · keine Übermittlung” notice. Disable real tel, mailto, WhatsApp, analytics, profile and submission actions here. Keep buttons useful by showing an honest preview of what would happen. Replace fake contact text with meaningful labels such as “Anrufen” and “Besichtigung anfragen”. Apply noindex to demos and exclude demos from production. Serve locally. If shared later, require actual access control. A robots directive is not privacy.
4. Keep the existing roller reveal, replay, mascot, blue #2F49E8, warm neutral sections, Archivo/Figtree typography, dark mode and reduced-motion behavior. No generic redesign. Use local, properly licensed font files if available. Keep usable fallbacks and no external font calls in a private demo.
5. Check every local target and fragment, valid JSON-LD, the generated CSS/JS and images. Compare the original with the rebuilt homepage, 1160 page, one specialist page and Impressum. Test 390×844 and 1440×900. Preserve the full original demo route set. Record any differences and repeatable commands in docs/werner-status.md. No deployment.
```

## 02 · Fix the price calculator and the enquiry it produces

```text
Continue from the current local build and docs/werner-status.md. Work in _build/site_src.js, _build/calc_html.py, the shared cta() in _build/build.py and styles.css as appropriate. Rebuild and test. Protect the current visual identity. Do not change the business’s price assumptions silently.

Reproduce the following in a fresh browser first. On initial load, the sample 55 m² estimate is checked for inclusion even if the user goes straight to Kontakt. Clearing the area leaves the previous quote in #est. With 2.6 m height, white paint, small holes/cracks, furnished, ceilings included, no wallpaper and no extras, the original shows €1,940–€3,150 at 64 m² but €1,870–€3,040 at 65 m². Its bulk(area) changes the multiplier for the whole painted area.

Implement these rules.
- Separate a displayed example, user input, a valid result and an explicitly attached estimate. No stored sample on first load. No automatic attachment on general contact visits. Do not silently include the prefilled example rooms. Allow an intentional 55 m² job by accepting an explicit entry or confirmation.
- Only a valid, deliberately confirmed estimate can enter the enquiry. “Mit dieser Schätzung anfragen” should show the matching summary and allow removal. Direct enquiries always work without a quote. If the estimate changes, invalidate its old attachment. On invalid/empty input clear prices, bars, days, #est, stored estimate and outbound data. Reset should clear both modes. Prevent stale data across reloads, district and specialist pages. Ignore obsolete werner-est and werner-calc-v1 state when migrating. Preserve theme preferences. Never store contact details.
- Enforce meaningful numerical bounds and room dimensions independently of native form validation. Test empty, negative, zero, extreme and malformed inputs, comma decimals on mobile, deleting all rooms and extra-only jobs. Allow a normal non-price enquiry when a job cannot be priced. Keep the interface functional with storage disabled.
- Extract testable, pure calculation logic. Use continuous or marginal volume tiers on painted area with positive incremental prices. Preserve the separation of walls, ceilings, prep, travel, furniture, extras and minimum charges. For example, apply a discount only to the surface within the additional tier. Explain any numerical changes and list the rate choices Werner must confirm. Never invent approved rates or VAT status. Match bar totals to the midpoint, accounting for rounding and minimum charges.
- In the mobile #preise view put the mode and area first. Collapse the diagram and instructions under “Wie messe ich richtig?” Keep the drawing visible on wide screens. Group rarely used extras under “Zusätzliche Lackierarbeiten”. Show a compact updated range and a clear next action without obscuring inputs or the on-screen keyboard. At 390×844 the initial area field must be visible after tapping “Preis berechnen” without another scroll.
- Support an approved-price mode and a details-only mode. In the latter, collect dimensions and useful scope without displaying amounts, estimated days, savings or unapproved tax statements anywhere. Update headings, district links, metadata and FAQs consistently. Demo amounts must say “Beispielpreise · noch nicht vom Betrieb bestätigt”.

Automate both endpoints of the estimate across every whole apartment area from 5 to 500 m², and around 40, 120 and 200 m² of PAINTED surface. Values must be finite, low <= high, and nondecreasing when size alone increases. Include the 64/65 case, the 71 m² example and the direct-contact, invalidation, removal, navigation and refresh paths. Report before/after numbers and tests. Keep all work local.
```

## 03 · Design an authentic project gallery and personal introduction

```text
Continue from the local Malerei der Werner build. Read docs/werner-status.md if present. Implement the actual design in the generator and CSS. Keep “Der freundliche Maler aus Ihrem Grätzl.”, the mascot, the roller entrance and the large primary action. Keep phone and site-visit actions accessible without waiting for animation.

The eye should move from the familiar flyer character to evidence of real work. Use editorial photography, dark type, generous whitespace, existing warm neutrals, and blue only for actions or small labels. Avoid stock painters, fake badges, star counters, auto-playing galleries or repeating cards. Make these specific changes.

1. Just below the hero, make a single featured project possible. In the private demo only, show “Projektidee · noch nicht ausgeführt” and “Eine Wohnung in Ottakring” with a concise future-tense description of what would be documented. Use the existing room illustration or restrained line drawings with “Vorher”, “Während der Arbeit” and “Nachher” as the photo plan. Never simulate work or display sample photography as a real commission. No family details or street address.
2. Build an optional complete project template. With approved real photos, show matching before/after views at the same aspect ratio and crop. Use explicit side-by-side labels on desktop and a keyboard-operable toggle or stacked images on mobile. Show both versions without JavaScript. Keep detail photos of preparation and careful edges below, then a short account of the actual job. End with “Ähnliches Projekt anfragen” which passes only a neutral project reference and never auto-attaches a price or someone else’s dimensions.
3. Use a small local data file for projects and a separate one for optional customer statements. Distinguish planned, draft and approved. Export only approved, consented photographs, texts and quotes to the public build. Exclude source images, drafts and private notes from HTML, JSON, asset folders, sitemaps and summaries. Hide a section, navigation link and related spacing entirely when it has no approved content. One completed project should look intentional. Allow several later without duplicating markup.
4. Add a concise “Wer ist der Werner?” section using a real, approved portrait and one or two confirmed facts about his work. If the portrait is absent, use his existing illustrated head only as branding. If facts are missing, omit the biography in production. Do not invent years of experience, crew size, promises or credentials.
5. Allow an optional dated personal account below a genuine project. No fake quotes, ratings, names, fabricated review totals or review schema. For the proposed swap, display a visible disclosure next to any approved first-person account. Suggested wording once the exchange has happened: “Ich habe die Website für Malerei der Werner gestaltet. Im Gegenzug hat der Betrieb unsere Wohnung ausgemalt.” The statement itself stays empty until Risto writes it. No Google review for this exchange.
6. Implement an understated “So läuft’s ab” section near the enquiry for the steps Werner confirms. Candidate labels are “Anfragen”, “Vor Ort besprechen”, “Angebot erhalten”, “Ausmalen und übergeben”. Avoid implying free visits or fixed turnaround.

Check the hero, project and contact area in both themes at 320, 390, 768 and 1440 px. Provide desktop/mobile screenshots of the private concept and a production-like empty state. Use local test fixtures for layout testing only. No public deployment.
```

## 04 · Prepare the phone demonstration and flyer journey

```text
Use the existing project and status notes. Finish the private demo, not a live site. A painter should understand in under a minute what happens after someone scans the flyer and which details arrive in an enquiry. Work in _build/build.py, its shared cta(), _build/site_src.js and styles.css. No external send, account changes, real phone links or public hosting.

- Create a private, unlinked presentation page outside the public build. Show assets/flyer-graetzl.webp alongside the current homepage concept, labelled “Ihr Aushang” and “Ihre Website”. Provide a button that opens the real local homepage demo with its animation. Keep this page out of customer navigation. Do not make a QR code pointing to localhost or the assumed domain.
- On a 390 px phone, keep clear actions for “Preis berechnen” or “Projekt beschreiben” and “Besichtigung anfragen”. Keep the header phone action clear. Avoid a third competing primary button. In demo mode phone actions should explain the intended call without dialing.
- Use the shared form everywhere. Ask for name, one contact method, optional district, approximate timing and a brief description. Use the district already selected by cta(d). Let visitors change it. Support a direct no-price enquiry. Keep price inclusion optional and transparent. Label the demo action “Anfrage ansehen”. Show a readable preview of what Werner would receive with “Vorschau · Es wurde nichts versendet.” Show no empty fields, stale amounts or demo contact data.
- Add an optional private “Beispiel ausprobieren” path on the presentation page only. Show a clearly labelled hypothetical 71 m² enquiry in Ottakring with walls and ceilings. Never prefill unrelated users’ forms or retain example data after leaving the example. Present both with-prices and details-only modes. A third path shows the planned project page from prompt 03.
- Check keyboard navigation, focus, back navigation, touch targets, sticky header anchors, reduced motion and both themes. Test that the resulting preview makes no external network requests. Ensure the UI does not report delivery. Rebuild, test and provide a simple local launch command, the demo entry path and a short German walkthrough. Stop before any live integration.
```

## 05 · Deliver enquiries to an inbox and offer optional WhatsApp

```text
Read the current project and status notes. Implement the working enquiry path for Malerei der Werner. Preserve private demo mode and its no-send contract. Do not send live messages, enable a public endpoint, change accounts or deploy.

Inspect the real hosting environment or repository configuration first. The uploaded version is static and starts a mailto link. If a usable backend already exists, extend its conventions. Otherwise provide a small, isolated server-side handler and a documented static-site integration. Use a local test transport that captures mail only in the test session and a configurable production transport. No mandatory paid dependency or framework migration. If hosting or recipient details are unknown, document the remaining connection steps and keep live submission disabled.

Implement progressive enhancement for a real POST action. Validate on the server and client. Require a name and a valid phone or email, accept +43 and local numbers, and keep district, timing and description optional. Use a trusted recipient and sender configured only on the server. Set Reply-To only for a valid email address. Use bounded inputs, spam protection, rate limiting, duplicate-submit protection, safe text formatting and a meaningful error response. Keep credentials, raw messages, phone numbers and emails out of browser logs, URLs, analytics and static output. Do not trust client-supplied prices. Recompute approved estimates server-side from validated inputs or omit the amounts. Never imply that an estimate is a binding offer.

Use German pending, error and success states. Preserve inputs on error. Display success only after acceptance by the configured transport. Label a manual email fallback “E-Mail-Programm öffnen”. Where a phone call is offered, use only a verified number.

If Werner confirms a dedicated WhatsApp number and wants to receive photos, add a secondary “Fotos per WhatsApp schicken” action. Use a click-only link to the confirmed international number and a short generic greeting. Explain that users attach photos themselves in WhatsApp. Never copy contact fields, photos, addresses or calculator details into its URL. No embedded chat widget, trackers or automatic opening. Hide this channel unless configured.

Test with a local capture transport and dummy data. Include valid phone-only and email-only enquiries, stale-quote removal, missing details, a rejected send, offline retry, duplicate taps, rapid submissions, tampered prices and the no-JavaScript fallback. Show the German message as the painter would receive it. Report what still needs an authorised live delivery check.
```

## 06 · Confirm the business facts and prepare the flyer

```text
Use the existing static generator. Review _build/build.py, _build/districts_data.py and _build/services_data.py plus the production-facing metadata. Prepare a short German checklist in docs/werner-freigabe.md. Collect decisions in one file and make the generator consistently use confirmed facts.

- Verify display name, owner, qualifications, actual services, districts, hours, whether customers visit the address, phone, WhatsApp, inbox, domain, rates, VAT wording, minimum job, site visit terms, availability and whether pricing should be visible. Never infer actual services from a licence alone. The 1160 copy promises evening/weekend work for businesses. Check similar claims across every district. Search for promises about gilding, signs, mould, handover, deadlines, parking and drop-offs. Flag for confirmation or omit them.
- Use only approved services in home sections, menus, footer, district text, FAQs, project links, structured data, sitemap, llms.txt and llms-full.txt. Preserve all original routes in the local archive. Exclude unapproved pages from the public build and remove broken links. Keep helpful neighbourhood-specific content. Do not imply 23 offices or invent local clients. Feature the future project on the 1160 page only once approved.
- Replace assumed contact values everywhere, including hard-coded hours in business(), source JS substitutions, canonical links and social cards. Do not expose a customer’s address anywhere. Keep the legal business address separate from a directions link. Flag incomplete Impressum and privacy information for review against the actual hosting, form transport, browser storage, fonts and messaging links.
- Prepare an accessible QR destination for the flyer. Use a stable short URL under a domain controlled by Werner that leads to the correct mobile action in either pricing mode. Show a short fallback URL on the print layout. Use “Wohnung ausmalen lassen?” and “Projekt anfragen” if prices are hidden. Keep the original mascot and flyer style. Generate a print-ready QR only after a real URL is confirmed and the destination has been verified. Until then use an unmistakably non-scannable layout guide in a private mockup. Never print speculative details. Check the real code by decoding it and testing an actual print on two phones when available.
- Write a handover checklist for Werner’s ownership of domain, email, hosting, Search Console and Google Business Profile. Include checking for an existing profile, owner access, service area, approved photos, and a neutral review link for genuine, independent customers. Do not create a duplicate profile, promise rankings, initiate verification or change any account.

Keep all changes local. Report which customer-facing claims remain unverified and which features are off as a result.
```

## 07 · Check the public build without publishing

```text
Audit the latest Malerei der Werner project locally. Read the status notes, preserve user work and fix regressions you reproduce. Do not deploy, register a domain, submit a real lead or touch live accounts.

1. Rebuild the private demo and the public candidate into clean separate directories. Repeat with the same config and date. Compare output manifests, allowing only explained differences. Check the generator never removes originals. Keep _build, draft records, raw images, original flyer photos, test fixtures, notes, environment files, private screenshots and credentials outside the deployable output.
2. Crawl every generated public page. Test local links, fragments, titles, canonical URLs, sitemap, social image, robots intent, JSON-LD parseability and agreement between contact details, services and visible content. Check that the release contains no fake numbers, provisional emails, assumed domain, draft notes, sample projects or unsupported testimonials. Test disabling pricing and unapproved services. A missing required fact should block release readiness while leaving the private demo usable.
3. Test 320, 390, 768, 960 and 1440 widths in both themes. Check zoom, menu, Escape and focus, keyboard controls, readable contrast, reduced motion, narrow result bars, hero replay, image layout stability, gallery labels, form errors and smooth navigation. Verify basic contact access with scripts disabled. Inspect real screenshots.
4. Repeat the calculator tests from 02. On a clean visit go directly to contact, then test calculating, attaching, editing, removing, clearing, reloading and switching pages. Check 64 to 65 m². Validate district preselection and no leakage of the 71 m² example. Test form success and failure with a mock backend. Confirm no request leaves the private demo.
5. Produce docs/werner-release-check.md with commands, measured results, changed files, screenshot locations, exact remaining blockers, owner decisions and manual checks. Distinguish tested, untested and blocked. Include a short walkthrough for the 1160 customer journey. Do not declare email delivery, Google verification or publication complete without evidence.
```

## 08 · Publish-ready case study after the job

```text
Implement the finished apartment case study in the existing project template, using only the actual approved originals, verified work notes and genuine words supplied by the participants. Work locally. Never publish. If no approved content is available, leave the production section hidden, create a private photo intake checklist and finish the template and tests with explicitly labelled non-photographic test fixtures.

Use “Wohnung ausmalen in Ottakring” as a candidate title. Show 71 m² only when confirmed and approved. Describe the starting condition, agreed work, preparation, painting, finish and handover. Use real examples of the painter’s choices. Confirm the products, duration, number of coats and repairs with Werner. Omit unknown items. Do not assume that every room was painted. Do not write an endorsement in Risto’s voice.

For each matched room pair use an identical crop and perspective where possible. If angles do not match, use separate labelled photographs. Preserve honest colour and defects. No synthetic improvement, object replacement, fake “before” state or invented finished work. Strip location and other private metadata from output copies, preserve originals outside the public directory, and check reflections, recognisable windows, family photos, addresses, documents, children, faces and unrelated possessions. Only use consented material. Generate responsive image sizes, dimensions and descriptive German alt text. Load below-fold images lazily.

On the homepage show one strong matched pair and a link to the full project. On the 1160 district page link to the same canonical case study. Include one clear “Besichtigung anfragen” action. Use a readable page without JavaScript and optional accessible comparison controls.

Keep the factual project story independent of any testimonial. A personal statement is optional and may appear only after completion, supplied verbatim with permission. Place the disclosure next to it in normal-size text. Suggested wording once true: “Ich habe die Website für Malerei der Werner gestaltet. Im Gegenzug hat der Betrieb unsere Wohnung ausgemalt.” Do not present Risto as an independent reviewer, manufacture praise, add Google branding, star ratings or submit an external review. If the site shows consumer reviews, include a truthful explanation of whether and how their origin is checked. Never invent a verification process.

Provide a private local proof for both parties. Only approved media, copy, attribution and disclosure may be included in the public candidate. Allow the story to run without the quote. Test turning approval off and rebuilding to ensure text, generated image files, metadata, cards, links and sitemap entries disappear. Rerun prompt 07 and report remaining manual decisions.
```

## Optional · Claude Design visual brief

Use this separately if you want to explore the layout before coding prompt 03. Supply the existing homepage at desktop and mobile widths, the flyer, and the original Werner artwork. If Claude Design cannot open the ZIP, supply screenshots and the relevant assets individually. Give the approved design to Claude Code as a visual reference alongside prompt 03.

```text
Design a precise, responsive extension of the existing Austrian painter’s website “Malerei der Werner”. This is a private design review. Use the supplied site and assets as the visual reference. Show the result in Austrian German at 390×844 and 1440×900. Also check 320 px. Preserve the existing roller, face, royal blue #2F49E8, warm #F3F1EC background, near-black text, Archivo headings, Figtree body and generous spacing. Keep the hero recognisable and its main actions above the fold.

Deliver three linked views.

A. A mobile-first homepage with “Der freundliche Maler aus Ihrem Grätzl.” and two simple actions. Use “Projekt beschreiben” when prices are hidden. Show a featured project immediately below the hero. Use this draft heading and copy in the private concept only.

“Projektidee · noch nicht ausgeführt”
“Eine Wohnung in Ottakring”
“Wie schützt man Möbel und Böden, wenn die Wohnung bewohnt ist? Hier möchten wir zeigen, wie aus den ersten Vorbereitungen das fertige Zimmer wird.”
“Geplanten Ablauf ansehen”

B. An uncluttered project detail view. Wide images do the work. On mobile let people switch between the same view labelled “Vorher” and “Nachher” with two obvious controls. On desktop use matched side-by-side views. Show the preparation in a separate photo sequence with short captions. Use the supplied room sketch or obvious drawing panels for unfilled image slots, never pretend a job has happened. In the private concept use “Geplante Aufnahmen” and describe what will be photographed. For the finished layout demonstrate where an optional personal account and a visible barter disclosure would appear using design annotations outside the website. Do not write a quote, show stars or fabricate credentials. A clear “Besichtigung anfragen” action ends the page.

C. An enquiry view that starts with room size and offers the measuring diagram on demand. Show the difference between confirmed public prices and a details-only request. Include an optional summary with a remove action and a no-estimate state. The private button says “Anfrage ansehen”. Show the painter’s preview with the line “Vorschau · Es wurde nichts versendet.”

Provide an empty public state where all unapproved work, testimonials and unused headings disappear. Include one dark-mode view and a short handoff with spacing, typography, crops, button states, mobile reading order and changes relative to the source site. No generated people, fake interiors, stock photography, new logo, branding overhaul, deployment or outgoing communications.
```

## Field checklist for Risto

**Before the visit**

- Ask which jobs Werner actually wants, how he prefers to receive enquiries and whether he wants public prices.
- Ask for his normal estimate with labour and materials shown separately. Agree on rooms, ceilings, number of coats, preparation, moving and protecting furniture, cleanup and dates.
- Agree on where images can appear, the level of location detail, who may be visible and who approves the final selection. The website, social media and a personal design portfolio are separate uses.

**Before painting**

- Pick one wide view from the doorway and a second view of a wall or corner. Take a quick note of position, camera height, lens and light. Repeat the same views after completion.
- Photograph only genuine details that need attention. Clear family photos, paperwork, identifying views and reflections first. Keep original files private.
- Example local filenames are `wohnzimmer-01-vorher.jpg`, `wohnzimmer-01-arbeit.jpg` and `wohnzimmer-01-nachher.jpg`. Use matching numbers for the same viewpoint.

**During the job**

- Capture protection of floors and furniture, surface preparation, careful work around a corner or frame, and the main painting. Skip steps that do not apply. Ask permission before photographing anyone.
- Ask “Was war hier besonders wichtig?” and “Warum haben Sie sich für diese Lösung entschieden?” Write down Werner’s exact answer.

**After the job**

- Repeat the two wide views in comparable light. Photograph a finished detail and the room after cleanup. Keep six to ten useful photos.
- Check every claim with Werner. Let both sides approve the selection and wording. Publish only the authorised version.
- If you want to contribute a personal account, write it after the handover. What did you agree on? What did you actually observe? What changed in daily use? Include the exchange disclosure. The case study works without a testimonial.
