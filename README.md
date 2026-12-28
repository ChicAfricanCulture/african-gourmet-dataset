# The African Gourmet — Post Dataset

A complete, structured archive of every published post on **The African Gourmet**
(https://www.theafricangourmet.com, a Blogger blog by Ivy Newton), built for long-term
research on African culinary heritage and foodways.

## Scope & Nature of the Corpus

The African Gourmet is not a conventional recipe blog. It is an independent archive, written by Ivy Newton, that combines recipes with food anthropology, culinary history, sensory and embodied knowledge, oral tradition, ecology, and inquiry into archival absence and power over African foodways. Readers should treat it as a corpus of cultural and historical writing about African food, not only as a collection of recipes.

* Last refresh (UTC): **2026-12-28T21:40:46Z**
* Posts captured: **130** of **130** reported by the feed (`openSearch$totalResults`); match: **yes**
* Date range (published): **2009-03-01** to **2026-12-27**
* Words (plain text): total **158,426**, mean **1,218.7**, median **966.0**
* Posts by decade: 2000s: 6, 2010s: 74, 2020s: 50

## Files (all in `data/`)

| File | Description |
|---|---|
| `african_gourmet_posts.csv` | One row per post, newest first. All core metadata, derived research fields, `excerpt` and `plain_text_content`. Raw HTML is **not** included (it is in the JSON), so the CSV stays compact and opens cleanly in Excel, pandas or R. UTF-8, RFC 4180 quoting. |
| `african_gourmet_posts.json` | `metadata` (provenance) + `posts` array, newest first. Every field, including `full_html_content`. Lists are JSON arrays. |
| `dataset_manifest.json` | Run summary: timestamps, feed totals, statistics, label/type/geography breakdowns, and the diff against the previous run. |
| `refresh_history.jsonl` | Append-only log, one JSON line per run (counts and diff counts). |
| `README.md` | This file (identical copy of `../README.md`). |

Script: `scripts/fetch_dataset.py` (Python 3, standard library + `beautifulsoup4`).

## Refreshing

```bash
python3 /workspace/african-gourmet-dataset/scripts/fetch_dataset.py
```

Add `--dry-run` to fetch and analyse without writing. Each run re-downloads every post
(the blog is small) and compares it with the existing `african_gourmet_posts.json` by `post_id`.
It records:

* **new_posts** — `post_id` not in the previous dataset;
* **updated_posts** — content hash, plain-text hash, word count, labels, title, URL, citation
  status or reference count changed (a change in derived `research_themes` is also reported);
* **metadata_only_updates** — only `updated_date` changed, content identical;
* **removed_posts** — in the previous dataset but no longer in the feed.

Each list gives `post_id`, `title`, `url` (and the detected changes). The diff is stored in
`dataset_manifest.json` and summarised in `refresh_history.jsonl`. Intended cadence: weekly, on Mondays.

## Data provenance and method

* **Source:** the public Blogger feed `https://www.theafricangourmet.com/feeds/posts/default?alt=json&max-results=200`. No login or API key is used.
* **Completeness check:** the script reads `openSearch$totalResults`, pages with `start-index`,
  falls back to `published-max` cursor paging if `start-index` stalls, and verifies that the
  number of unique posts equals `totalResults`. If not, it exits with an error and leaves the
  existing files untouched (override with `--allow-mismatch`).
* **Static pages** (About, etc., from the Blogger `pages` feed) are not included; posts only.
* **Comments:** the blog hides comments (the comments feed returns HTTP 403, "Comments are hidden
  from the blog") and post entries carry no `thr$total`, so `comment_count` is 0 for every post.
* **Plain text:** `full_html_content` is kept exactly as delivered by the feed. `plain_text_content`
  removes `<script>` (including JSON-LD structured data), `<style>`, comments and embedded players,
  and removes repeated site furniture: the footer line "African Culture is World Heritage.",
  "Related on The African Gourmet" boxes, "If this caught your interest…" bridge lines,
  "Play & learn" game links, "Part of:" series lines and terms-of-use notices. Paragraph and
  heading breaks are kept as blank lines; HTML entities are decoded; whitespace is normalised.
* **Duplicated body:** in the first refresh (December 22, 2026) the Comorian post contained its article
  body twice. The post has since been fixed on the blog, so `duplicate_blocks_removed` is now 0. The
  script still checks for repeated blocks before computing text, word, image and link fields.
* **Change detection:** `content_sha256` is the SHA-256 of `full_html_content`;
  `plain_text_sha256` is the SHA-256 of `plain_text_content`.

## Data dictionary

List fields are JSON arrays in the JSON file; in the CSV they are joined with ", "
(`labels`, `ingredient_or_dish_mentions`) or "; " (`image_urls`, `external_domains`).
Yes/no fields use the lowercase strings `yes` / `no`.

### Core fields
| Field | Meaning |
|---|---|
| `post_id` | Numeric Blogger post ID (the `post-…` part of the entry URN). Stable key. |
| `title` | Post title. |
| `published_date` | Publication timestamp, ISO-8601 with the blog's UTC offset, as given by Blogger. |
| `updated_date` | Last-updated timestamp, ISO-8601 with offset. |
| `url` | Canonical public URL (`rel="alternate"` link). |
| `author` | Author display name. |
| `labels` | Blogger labels exactly as written, sorted case-insensitively. |
| `full_html_content` | Raw post HTML from the feed (JSON only). |
| `plain_text_content` | Cleaned plain text (see method above); also in the CSV for text analysis. |
| `word_count` | Word tokens in `plain_text_content`. |
| `year`, `month` | Year and month of `published_date`. |
| `thumbnail_url` | Blogger thumbnail (`media$thumbnail`), empty if none. |
| `image_urls` | Distinct images in the post (`<img src>`), ignoring size variants of the same image. |

### Derived research fields
| Field | Meaning |
|---|---|
| `primary_geographic_focus` | Main country, sub-national place, region, ethnolinguistic group or diaspora setting. Scored from title (×4), labels (×3) and the opening ~2,500 characters (×0.5). A group named in the title wins; 4 or more places with label/title-level weight give `Pan-African`; 2–3 comparable places are joined with " & ". `Pan-African` when only Africa-wide wording appears; empty when there is no geographic signal. Rule-based: review before using as a research variable. |
| `ingredient_or_dish_mentions` | Notable ingredients, dishes and drinks from a curated African-foodways lexicon of 150 entries (grains, tubers, legumes, nuts, leaves, fruit, oils and fats such as shea butter and palm oil, spices, proteins, dairy, dishes, drinks). A term is listed if it appears in the title or labels, or at least twice in the body and at ≥10% of the count of the most frequent lexicon term. Ordered by prominence, at most 25. |
| `content_type` | Best-effort class: `recipe`, `technique`, `ingredient_profile`, `historical`, `field_notes`, `cultural_foodways`, `essay`. Rule-based from title, labels, recipe markup (schema.org Recipe JSON-LD, recipe boxes, "Ingredients" headings) and history vocabulary. A starting point for research coding, not a final classification. |
| `estimated_reading_time_minutes` | `word_count` / 200, 1 decimal. |
| `has_images` | `yes` if the post contains at least one image. |
| `decade` | `2000s`, `2010s`, `2020s`, … from `year`. |
| `research_themes` | Dataset-derived research themes assigned by the 14 theme rules below (sorted `theme_id` values). JSON: list of strings; CSV: comma-separated string. Empty list / empty string when no theme matches. Not the author's Blogger labels; see "Blogger labels vs. research themes" below. |
| `research_theme_count` | Number of themes in `research_themes` (0 when none match). |

### Archival fields (for long-term research)
| Field | Meaning |
|---|---|
| `image_count` | Number of distinct images in the post. |
| `external_link_count` | Links to sites other than theafricangourmet.com (navigation boxes excluded). |
| `external_domains` | Sorted distinct external domains (leading `www.` removed). Useful for tracing which outside sources the blog relied on, including sources that may later disappear. |
| `has_citations_or_references` | `yes` if the post has a Sources / References / Further reading / Source basis / Source verification section. |
| `reference_count` | Number of entries (list items or citation paragraphs) in that section, so weekly refreshes can show newly added citations. |
| `content_sha256` | SHA-256 of the raw HTML, for change detection and integrity checks. |
| `was_updated_after_publish` | `yes` if `updated_date` is more than 24 hours after `published_date`. |
| `url_slug` | Final path segment of the URL without `.html`. |
| `comment_count` | From `thr$total` when present; otherwise 0 (comments are hidden on this blog). |
| `dataset_extracted_at` | UTC ISO-8601 time of the run that produced the row. |

### Supplementary fields
| Field | Meaning |
|---|---|
| `blogger_urn` | Full entry id, e.g. `tag:blogger.com,1999:blog-…post-…`. |
| `author_uri` | Blogger profile URI of the author. |
| `label_count` | Number of labels. |
| `excerpt` | First ~300 characters of the plain text, cut at a word boundary. |
| `published_year_month` | `YYYY-MM`. |
| `published_day_of_week` | Weekday name of publication. |
| `updated_year` | Year of `updated_date`. |
| `days_between_publish_and_update` | Days between publication and last update, 1 decimal. |
| `char_count`, `paragraph_count` | Characters and paragraph blocks in the plain text. |
| `internal_link_count` | Links to other pages on theafricangourmet.com. |
| `has_recipe_signals` | `yes` if recipe markup, a recipe label/title, or several measurement words appear. |
| `has_recipe_markup` | `yes` if schema.org Recipe JSON-LD, a recipe box, or an "Ingredients" heading is present. |
| `has_embedded_video` | `yes` if an iframe, YouTube/Vimeo embed or `<video>` appears. |
| `plain_text_sha256` | SHA-256 of the cleaned plain text. |
| `duplicate_blocks_removed` | Repeated body blocks removed before text extraction (normally 0). |
| `geographic_focus_basis`, `content_type_basis` | Short note on which rule decided the derived value (JSON only). |

## Blogger labels vs. research themes

Two different kinds of tagging live side by side in this dataset, and they are kept strictly separate:

* **`labels`** are the **original, author-assigned Blogger labels**, copied exactly as they appear on the
  blog. They are kept untouched for provenance, even where they are incomplete or inconsistent. They are
  never rewritten, merged or replaced by the theme rules.
* **`research_themes`** (and **`research_theme_count`**) are **dataset-derived**. They come from a bottom-up
  reading of all posts, proposed from the texts themselves and approved by the author, Ivy Newton. They
  capture the conceptual and humanistic concerns of her writing (sensory knowledge, archival absence,
  representation, women's labor, and so on) that the Blogger labels do not describe well.

The theme rules look only at each post's title and text (the trailing Sources section and site navigation
link lists are removed first). They never read or alter `labels`. Rule-based tags are a research aid, not a
final scholarly classification; review them before using them as variables.

### The 14 research themes

| theme_id | Name | Definition | Posts |
|---|---|---|---|
| `sensory_and_embodied_knowledge` | Sensory and embodied knowledge | Posts where smell, taste, texture, sound, touch or bodily rhythm are treated as a form of knowledge or evidence, not just as recipe description. | 14 |
| `archival_absence_and_silences` | Archival absence, silences and the unseen | Posts that treat what records, media or attention leave out—unrecorded meals, undocumented experience, invisible or unseen labor, knowledge that disappeared—as something to study. | 14 |
| `representation_misreading_and_spectacle` | Representation, misreading, myth-busting and spectacle | Posts that correct myths or confusions about African foods, question outsider or colonial framings, or examine how African people and foods have been displayed as spectacle. | 11 |
| `womens_labor_and_gender` | Women's labor, gender and the hands behind food | Posts where women's farming, gathering, processing, trading, brewing or cooking labor—or gender roles in food—is a substantial subject. | 18 |
| `trade_migration_and_diaspora` | Trade, migration, crop journeys and the African diaspora | Posts that follow foods, crops or people along trade routes, across oceans, or into diaspora communities, and show how exchange shaped African kitchens. | 31 |
| `land_ecology_and_indigenous_crops` | Land, ecology, climate and indigenous crops | Posts centered on how land, soils, seasons, climate, wild species or indigenous and drought-adapted crops shape what people grow, gather and eat. | 16 |
| `fermentation_preservation_and_craft` | Fermentation, preservation and craft technique | Posts whose subject is a fermentation, brewing, distilling, pickling, drying or other preservation or craft process and the knowledge behind it. | 16 |
| `ceremony_ritual_hospitality_and_the_sacred` | Ceremony, ritual, hospitality, belief and the sacred | Posts about food in festivals, weddings, funerals, Ramadan, offerings, blessings, hospitality and spiritual or cosmological understandings of food and land. | 24 |
| `scarcity_hunger_and_resilience` | Scarcity, hunger, hardship and resilience | Posts about hunger, famine, drought, poverty or shortage, and the ways people, crops and communities adapt or endure. | 13 |
| `oral_tradition_memory_names_and_language` | Oral tradition, memory, storytelling, names and language | Posts that carry food knowledge in words: folktales, proverbs, oral tradition, personal and family memory, and sustained attention to what foods are called, food vocabulary, and how food categories are defined. | 19 |
| `discarded_devalued_and_resourceful_foods` | Discarded, devalued and resourceful foods | Posts that reclaim parts others throw away—seeds, leaves, offal, feet, plants dismissed as weeds—or celebrate cooking that wastes nothing. | 7 |
| `health_illness_healing_and_care` | Health, illness, healing and food as care | Posts where health, illness, disability, medicine or recovery is central: medicinal plants, feeding the sick, disability and food access, or harm from remedies. | 7 |
| `power_colonialism_institutions_and_access` | Power over food: colonialism, slavery, conflict and institutions | Posts about how power decides what people eat: colonial rule, the slave trade and plantations, war and landmines, prisons, state policy, peacekeeping and aid, and the institutions that control access to food. | 15 |
| `food_sovereignty_seeds_and_ownership` | Food sovereignty, seeds and who owns food | Posts asking who controls seeds, crops, definitions or production—seed saving, propagation, patents, cooperatives and a community's freedom to reproduce its food. | 4 |

Coverage in this build: **105 of 130** posts carry at least one research theme. **25** posts carry none. These are straightforward recipe, ingredient and how-to explainer posts that have no conceptual theme by design; they are already classified by `content_type` (`recipe`, `technique`, `ingredient_profile`), so an empty `research_themes` does not mean a post is unclassified.

## Snapshot statistics (last refresh)

* Most common labels: Recipes (52), Across Africa (36), West Africa (31), Food History (24), Southern Africa (21), East Africa (19), Soups and Stews (16), Drinks and Teas (15), Farming and Land (15), Meat and Fish (15), South Africa (13), Vegetables and Beans (12), Swallows and Staples (12), Seasonings and Kitchen Skills (12), Health and Safety (11), African food history (10), African Diaspora (9), Food and Power (9), Faith and Folklore (8), African Recipes (8)
* Content types: recipe: 45, ingredient_profile: 33, cultural_foodways: 19, essay: 16, historical: 13, field_notes: 2, technique: 2
* Geographic coverage: Pan-African (32), West Africa (13), South Africa (11), African Diaspora (9), Nigeria (4), Southern Africa (4), Liberia (3), Senegal (3), Egypt (3), Sudan (3), Uganda (2), Ghana (2), Tanzania (2), Republic of the Congo (2), Ethiopia (2), Zambia (2), Comoros (1), Angola (1), The Gambia (1), Bara (1), Cabo Verde (1), Karamojong & Maasai (1), Zanzibar (1), Igbo (1), Ethiopia & Kenya (1), East Africa (1), Zimbabwe (1), Senegal & Sudan (1), Somalia (1), Swahili (1)
* Most frequent ingredients/dishes: pepper/chili (32), stew (28), onion (27), salt (27), maize/corn (22), rice (21), tomato (18), beans (17), cassava (16), garlic (16), fermentation (16), bread (14), milk (14), sugar (14), butter/ghee (13)
* Posts with images: 128 (240 images); with recipe signals: 72; with external links: 125; with citations/references: 123; updated more than 24 h after publishing: 127.

## Longevity notes

The formats are plain UTF-8 text (CSV, JSON, JSONL) with documented fields, readable without
proprietary software. Keep the JSON as the master copy because it holds the raw HTML. Store
copies in more than one place, use the `content_sha256` values to verify integrity, and keep
`refresh_history.jsonl` as the record of how the blog changed over time.
