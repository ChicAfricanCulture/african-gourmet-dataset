# African Gourmet thematic taxonomy: proposal for Ivy's review

**Status:** proposal only. `fetch_dataset.py` and the dataset exports were not modified.

**Corpus:** all 123 posts, using title + plain text with the trailing Sources section and navigation link lists removed.

## How this was built

- Read titles and opening/closing passages of all 123 posts; close-read conceptually rich posts across 2009-2026.
- Explored vocabulary frequencies and concept probes (sensory, absence, women, trade, ecology, etc.).
- Drafted 16 candidate themes, spot-checked keyword matches against the text, then tightened rules and merged to 14 themes.
- Ran the tightened rules over all 123 posts and spot-checked matched posts for precision.

## Design notes

- Themes are multi-label: a post can carry several themes.
- Original Blogger labels stay untouched; these themes are dataset-derived and should be stored in separate fields.
- Rules favour precision over recall: a post is tagged only when a theme is a real subject, so some light mentions are intentionally missed.
- To stay within 14 themes, two pairs were merged: colonial/slavery histories with conflict/institutions/access (both are about power over food), and oral tradition/memory with names/language. Each merged theme keeps its two component rule sets, so they can be split again if Ivy prefers.
- Match counts are prototype results from automated rules, spot-checked by reading; they are not hand-coded gold labels.

## Summary table

| # | theme_id | Label | Posts |
|---|---|---|---|
| 1 | `sensory_and_embodied_knowledge` | Sensory and embodied knowledge | 14 |
| 2 | `archival_absence_and_silences` | Archival absence, silences and the unseen | 12 |
| 3 | `representation_misreading_and_spectacle` | Representation, misreading, myth-busting and spectacle | 9 |
| 4 | `womens_labor_and_gender` | Women's labor, gender and the hands behind food | 15 |
| 5 | `trade_migration_and_diaspora` | Trade, migration, crop journeys and the African diaspora | 30 |
| 6 | `land_ecology_and_indigenous_crops` | Land, ecology, climate and indigenous crops | 16 |
| 7 | `fermentation_preservation_and_craft` | Fermentation, preservation and craft technique | 15 |
| 8 | `ceremony_ritual_hospitality_and_the_sacred` | Ceremony, ritual, hospitality, belief and the sacred | 22 |
| 9 | `scarcity_hunger_and_resilience` | Scarcity, hunger, hardship and resilience | 11 |
| 10 | `oral_tradition_memory_names_and_language` | Oral tradition, memory, storytelling, names and language | 17 |
| 11 | `discarded_devalued_and_resourceful_foods` | Discarded, devalued and resourceful foods | 7 |
| 12 | `health_illness_healing_and_care` | Health, illness, healing and food as care | 6 |
| 13 | `power_colonialism_institutions_and_access` | Power over food: colonialism, slavery, conflict and institutions | 15 |
| 14 | `food_sovereignty_seeds_and_ownership` | Food sovereignty, seeds and who owns food | 4 |

## Coverage

- Posts with at least one theme: **99 of 123**
- Posts with zero themes: **24**
- Average themes per post (all 123): **1.57**; among tagged posts: **1.95**
- Themes per post: 0 theme(s): 24 posts, 1 theme(s): 52 posts, 2 theme(s): 17 posts, 3 theme(s): 18 posts, 4 theme(s): 7 posts, 5 theme(s): 5 posts

The 24 untagged posts are mostly straightforward recipes and ingredient or how-to explainers. They are about cooking, ingredients or technique rather than one of the conceptual themes. If Ivy wants every post tagged, a neutral 'recipe_or_technique_explainer' fallback tag could be added.

Posts with zero themes:

- [3] How to Eat Fufu: Complete Guide to West African Staple Food (technique)
- [13] Umsila Wenkomo: South African Oxtail Stew, Nelson Mandela's Favorite (recipe)
- [14] Kei Apple Tomato Chutney: A South African Fruit Recipe (recipe)
- [25] Afternoon Tea Honey Cake Rooibos Honey Tea Loaf (recipe)
- [33] African Teeth Whitening Toothbrush Trees: Natural Miswak, Neem, and Siwak Twigs (essay)
- [35] Sudanese Aseeda (Asida) Recipe: A Honey and Butter Dessert (recipe)
- [41] Top 20 Largest Countries in Africa, Ranked by Size (essay)
- [49] Fried Obuunu Plantains – Recipe & Botany of a West African Staple (recipe)
- [51] Giant African Land Snail: Facts, Dangers, and Global Spread (ingredient_profile)
- [56] South African Apricot Beef Curry Recipe (Slow Cooker) (recipe)
- [57] Egyptian Pigeon: What It Tastes Like and How to Cook It (ingredient_profile)
- [64] Ugali vs Fufu: The Real Difference, Plus Both Recipes (ingredient_profile)
- [65] Easy Cabbage Recipe from Lesotho: Moroho with Papa (recipe)
- [68] African Pink Rice Island (recipe)
- [69] Lablab Beans: Safe Preparation and Kenya's Njahi Stew (recipe)
- [73] Millet and Sorghum: The Difference Between Africa's Old Grains (ingredient_profile)
- [75] West African Yams: How They're Grown, Plus a Sautéed Yam Recipe (ingredient_profile)
- [77] Three Ethiopian Eggplant Stew Recipes (recipe)
- [78] African Swahili Chicken Stew (recipe)
- [85] Ostrich Eggs with Nyimo: A Traditional Zimbabwean Snack (recipe)
- [92] Ghanaian Meat Pie Recipe: More Than the African Hot Pocket (recipe)
- [94] Water Quality for Cooking: Why the Water in Your Pot Matters (essay)
- [104] Mango Leaf Tea: How to Dry Mango Leaves and Brew Them (ingredient_profile)
- [109] Wood Ash Water in Cooking: An Old African Way to Soften Beans (ingredient_profile)

## Themes in detail

### 1. `sensory_and_embodied_knowledge`: Sensory and embodied knowledge

**Definition:** Posts where smell, taste, texture, sound, touch or bodily rhythm are treated as a form of knowledge or evidence, not just as recipe description.

**Matched posts:** 14

**Examples:** The First Machine: The Mortar and Pestle in a Mali Kitchen; Prison Food at Luzira, Uganda: Posho, Beans and Little Else; The Weight of Firewood: African Women and the Cooking Fire; The Kitchen Groove: How Rhythm Teaches West African Cooking

**Match logic:** A post matches if its title matches a title pattern, OR at least 1 distinct include pattern(s) match. Exclusion phrases are removed before matching.

**Search rules:**

```json
{
 "include_patterns": [
  "\\bsensory\\b",
  "\\bembodied\\b",
  "\\blanguage of touch\\b",
  "\\bkitchen groove\\b",
  "(?m)^\\s*Smell\\s*:",
  "(?m)^\\s*Sound\\s*:",
  "(?m)^\\s*Touch\\s*:"
 ],
 "title_patterns": [],
 "exclude_phrases": [
  "Explore the techniques and sensory knowledge behind specific dishes[^\\n]*"
 ]
}
```

**False-positive exclusions:** Ordinary recipe adjectives (fragrant, tangy, creamy, 'until fragrant') are deliberately NOT search terms; only analytic sensory vocabulary, sensory-profile labels, or a title promising taste counts.

**All matched posts:**
- [4] From Waste to Taste: The Papaya Seed’s Journey to a Peppery Tea (2009-04-24)
- [12] The First Machine: The Mortar and Pestle in a Mali Kitchen (2013-10-23)
- [15] She Feeds Africa – The Unseen Majority Who Feed a Continent (2014-06-01)
- [20] Prison Food at Luzira, Uganda: Posho, Beans and Little Else (2015-04-15)
- [21] Okra Plant Field Notes: Pods, Flowers and Seeds on One Plant (2015-04-20)
- [37] The Weight of Firewood: African Women and the Cooking Fire (2016-10-25)
- [38] Sudanese Moukhbaza: Sweet and Spicy Banana Chili Paste Recipe (2016-11-01)
- [74] Ndebele Neck Rings and Sorghum: How Idzila Ties to the Harvest (2019-04-20)
- [86] Pickled Eggs Are a Love Letter: A Ghanaian Fermentation Folktale (2023-07-28)
- [93] Indigenous Mathematics of the Hunt in Southern Africa (2025-01-06)
- [95] The Kitchen Groove: How Rhythm Teaches West African Cooking (2025-09-25)
- [96] Medicinal Tree Barks of West Africa: Old Remedies, New Risks (2025-10-03)
- [100] Mopane Worms: Southern Africa's Protein-Rich Edible Caterpillar (2025-12-02)
- [120] Drying Cerasee Leaves for Tea: Field Notes from a Florida Yard (2026-12-14)

### 2. `archival_absence_and_silences`: Archival absence, silences and the unseen

**Definition:** Posts that treat what records, media or attention leave out—unrecorded meals, undocumented experience, invisible or unseen labor, knowledge that disappeared—as something to study.

**Matched posts:** 12

**Examples:** Sarah Baartman: The Food Story the Records Left Out; Ota Benga's Food Story: From the Congo Forest to New York; From the Exhibition to Viral Feed: Turning Food Into Spectacle; Amasi Without the Cow: A question of belonging, propagation, and empty definitions

**Match logic:** A post matches if its title matches a title pattern, OR at least 1 distinct include pattern(s) match. Exclusion phrases are removed before matching.

**Search rules:**

```json
{
 "include_patterns": [
  "\\bthe records? (left out|skip\\w*|never|did not keep)",
  "\\brecords left out\\b",
  "\\bno surviving record\\b",
  "\\bnever named a single meal\\b",
  "\\bwent unrecorded\\b",
  "\\bleaves the rest blank\\b",
  "\\babsence as data\\b",
  "\\bthe absence is not\\b",
  "\\bselective documentation\\b",
  "\\bwhat is typically unrecorded\\b",
  "\\bunseen\\b",
  "\\bwhat disappears is\\b",
  "\\bclips leave out\\b",
  "\\bwhat the clips leave out\\b",
  "\\bkept coming back to one absence\\b",
  "\\bforgotten, the knowledge\\b",
  "\\bwhen the names and methods are forgotten\\b",
  "\\bcould not find a study\\b",
  "\\bremain invisible to you\\b",
  "\\binvisible labor\\b",
  "\\b(real meals|meals) went unrecorded\\b"
 ],
 "title_patterns": [
  "left out",
  "unseen"
 ],
 "exclude_phrases": [
  "open research gaps",
  "in the absence of",
  "absence of (gluten|baking soda|visible damage|contrast|witnessed)",
  "leaves absent",
  "\\babsent\\b(?= or minimal)",
  "invisible scientific processes",
  "they are not recorded in ethnographic sources",
  "not recorded in ethnographic"
 ]
}
```

**False-positive exclusions:** Excludes the 'open research gaps in The African Fermentation Catalog' boilerplate, literal 'in the absence of X' substitution notes, botanical 'absence of visible damage', and sensory-profile 'absence of contrast'.

**All matched posts:**
- [15] She Feeds Africa – The Unseen Majority Who Feed a Continent (2014-06-01)
- [20] Prison Food at Luzira, Uganda: Posho, Beans and Little Else (2015-04-15)
- [21] Okra Plant Field Notes: Pods, Flowers and Seeds on One Plant (2015-04-20)
- [37] The Weight of Firewood: African Women and the Cooking Fire (2016-10-25)
- [42] Sarah Baartman: The Food Story the Records Left Out (2016-12-24)
- [52] Ota Benga's Food Story: From the Congo Forest to New York (2017-10-03)
- [87] What Grows at the Desert’s Edge: Food in Africa’s Drylands (2023-10-11)
- [99] How Polio Survivors in Kano, Nigeria Struggle to Reach Food (2025-11-26)
- [113] The Unseen Hands Behind a Cup of Hibiscus Tea (Plus a Bissap Recipe) (2026-11-18)
- [114] Why Some Maasai and Karamojong Herders Drink Blood and Milk (2026-11-24)
- [117] From the Exhibition to Viral Feed: Turning Food Into Spectacle (2026-12-04)
- [121] Amasi Without the Cow: A question of belonging, propagation, and empty definitions (2026-12-18)

### 3. `representation_misreading_and_spectacle`: Representation, misreading, myth-busting and spectacle

**Definition:** Posts that correct myths or confusions about African foods, question outsider or colonial framings, or examine how African people and foods have been displayed as spectacle.

**Matched posts:** 9

**Examples:** Bambara Groundnuts and Peanuts Are Not the Same; Growing Apples in Africa: How Apples Thrive from the Cape to the Equator; Why Some Maasai and Karamojong Herders Drink Blood and Milk; From the Exhibition to Viral Feed: Turning Food Into Spectacle

**Match logic:** A post matches if its title matches a title pattern, OR at least 1 distinct include pattern(s) match. Exclusion phrases are removed before matching.

**Search rules:**

```json
{
 "include_patterns": [
  "\\bstereotyp\\w*",
  "\\bexoticiz\\w*",
  "\\bspectacle\\b",
  "\\bhuman zoo\\b",
  "\\bworld'?s fair\\b",
  "\\bmisconception\\w*",
  "\\boften confused\\b",
  "\\bobscuring\\b",
  "\\blike many things people believe\\b",
  "\\bisn'?t true\\b",
  "\\bwhat is true and what is myth\\b",
  "\\bnot the same thing as\\b",
  "\\bpresented as a window\\b",
  "\\btravel host\\b",
  "\\bmockery\\b",
  "\\bmythical \\\"?authentic",
  "\\bdisplayed\\b",
  "\\bviral feed\\b",
  "\\ba list is not a map\\b",
  "\\bexhibited in\\b",
  "\\bexhibition\\b",
  "\\bwas exhibited\\b",
  "\\bhuman zoos?\\b",
  "\\bmyths?\\b"
 ],
 "title_patterns": [
  "not the same",
  "myth",
  "spectacle",
  "exhibition"
 ],
 "exclude_phrases": [
  "exotic pet",
  "myth, its characters",
  "myth provides",
  "mere \\\"myths\\\"",
  "mythical \\\"authentic\\\"",
  "Banana God Myth",
  "vegetation exhibited",
  "\\bexhibit(s|ed|ing)? (greater|significant)",
  "embedding the myth",
  "The myth provides",
  "the myth's active life",
  "food-related myths and folktales",
  "Banana God Myth"
 ]
}
```

**False-positive exclusions:** Excludes 'exotic pet trade', and 'myth' used for a folktale's story content (banana folktale). 'Not the same' in titles counts (Bambara vs peanut) but body 'not the same' alone does not, since it is often a cooking comparison.

**All matched posts:**
- [0] African Countries: 54 Nations, Five Regions, and the Spice Jar That Tells Them Apart (2009-03-01)
- [34] Bambara Groundnuts and Peanuts Are Not the Same (2016-09-03)
- [42] Sarah Baartman: The Food Story the Records Left Out (2016-12-24)
- [52] Ota Benga's Food Story: From the Congo Forest to New York (2017-10-03)
- [54] Growing Apples in Africa: How Apples Thrive from the Cape to the Equator (2017-11-01)
- [74] Ndebele Neck Rings and Sorghum: How Idzila Ties to the Harvest (2019-04-20)
- [83] Baobabs Unbelievable Water Storage (2023-06-01)
- [114] Why Some Maasai and Karamojong Herders Drink Blood and Milk (2026-11-24)
- [117] From the Exhibition to Viral Feed: Turning Food Into Spectacle (2026-12-04)

### 4. `womens_labor_and_gender`: Women's labor, gender and the hands behind food

**Definition:** Posts where women's farming, gathering, processing, trading, brewing or cooking labor—or gender roles in food—is a substantial subject.

**Matched posts:** 15

**Examples:** She Feeds Africa – The Unseen Majority Who Feed a Continent; The Weight of Firewood: African Women and the Cooking Fire; The Fisherwomen of the Dawn: Nigerian Canoe Fishing, Cane Poles and Fish Stews; Domoda: The Gambia's Peanut Stew, From the Shell to the Cook's Pot

**Match logic:** A post matches if its title matches a title pattern, OR the body+title contains at least 3 include-term hits. Exclusion phrases are removed before matching.

**Search rules:**

```json
{
 "include_patterns": [
  "\\bwomen\\b",
  "\\bwomen's\\b",
  "\\bwomen’s\\b",
  "\\bfisherwomen\\b",
  "\\bwomen's gold\\b",
  "\\bfemale lines\\b"
 ],
 "title_patterns": [
  "women",
  "fisherwomen",
  "\\bshe feeds"
 ],
 "exclude_phrases": [
  "pregnant women",
  "women's day",
  "women's health",
  "women's regiments",
  "(Black )?women[’']s bodies",
  "showing Black women"
 ]
}
```

**False-positive exclusions:** Requires at least 3 mentions of women/women's (or a title mention), so incidental references (e.g. 'not for pregnant women', a burial on Women's Day) do not qualify.

**Borderline matches noted in spot-check:**
- [119] When the Soil Becomes the Enemy: Farming in the Landmine Fields of Angola: Borderline: women appear as landmine victims and deminers, not mainly as food workers.

**All matched posts:**
- [10] Marula Fruit: Buganu Wine, Elephants and a Royal Festival (2012-03-10)
- [15] She Feeds Africa – The Unseen Majority Who Feed a Continent (2014-06-01)
- [32] Attiéké Poisson: Côte d'Ivoire's Fish and Fermented Cassava Plate (2016-08-01)
- [34] Bambara Groundnuts and Peanuts Are Not the Same (2016-09-03)
- [37] The Weight of Firewood: African Women and the Cooking Fire (2016-10-25)
- [44] Zulu Beer Making: Utshwala and the Sorghum Beers of Southern Africa (2017-07-01)
- [62] Cooking with Shea Butter: Coconut Curry Mixed Nuts Recipe (2018-02-06)
- [74] Ndebele Neck Rings and Sorghum: How Idzila Ties to the Harvest (2019-04-20)
- [82] What Is Shea Butter? Can You Eat It? (Food-Grade Guide) (2023-05-27)
- [91] How Tanzania's Ujamaa Villages Changed Family Food and Farms (2024-12-29)
- [102] The Farm Terraces of Ethiopia's Konso and Kenya's Marakwet (2026-01-23)
- [106] The Fisherwomen of the Dawn: Nigerian Canoe Fishing, Cane Poles and Fish Stews (2026-05-13)
- [118] Domoda: The Gambia's Peanut Stew, From the Shell to the Cook's Pot (2026-12-07)
- [119] When the Soil Becomes the Enemy: Farming in the Landmine Fields of Angola (2026-12-10)
- [122] Comorian Food: M'tsolola, Pilao and the Grand Marriage Feast (2026-12-19)

### 5. `trade_migration_and_diaspora`: Trade, migration, crop journeys and the African diaspora

**Definition:** Posts that follow foods, crops or people along trade routes, across oceans, or into diaspora communities, and show how exchange shaped African kitchens.

**Matched posts:** 30

**Examples:** Bamia na Nazi: Tanzanian Curried Coconut Okra Recipe; Falafel and Hush Puppies: Two Fritters, One African Thread; Cassava's Journey to Africa: The Root That Can Poison or Feed; African Nova Scotian Food Culture: Salt Cod, Chow-Chow and 240 Years of Black Cooking in Canada

**Match logic:** A post matches if its title matches a title pattern, OR at least 1 distinct include pattern(s) match. Exclusion phrases are removed before matching.

**Search rules:**

```json
{
 "include_patterns": [
  "\\bdiaspora\\b",
  "\\btrade routes?\\b",
  "\\bindian ocean trade\\b",
  "\\bcolumbian exchange\\b",
  "\\btransatlantic\\b",
  "\\bslave trade\\b",
  "\\bportuguese traders\\b",
  "\\barrived (in|from) africa\\b",
  "\\bcame from south america\\b",
  "\\bcame from the americas\\b",
  "\\barrived from the americas\\b",
  "\\bcaribbean\\b.{0,60}\\b(african|africa|link)",
  "\\bamerican south\\b",
  "\\bnova scotia\\w*",
  "\\bboth sides of the ocean\\b",
  "\\bcarried (across|to) the atlantic\\b",
  "\\bimmigrant\\b",
  "\\bjourney to africa\\b",
  "\\bcaravan\\w*",
  "\\bcrop(s)? from the americas\\b",
  "\\bcrops from the americas\\b"
 ],
 "title_patterns": [
  "diaspora",
  "journey to africa",
  "nova scotian",
  "caravan",
  "lost banana trade"
 ],
 "exclude_phrases": [
  "Lost & Found Diaspora Kitchen[^\\n]*",
  "diaspora-friendly adaptation",
  "Caribbean, Pacific Island or African grocery stores",
  "Asian, Latin, African, Caribbean, and halal markets",
  "Caribbean \\(in Jamaica they're called callaloo\\)",
  "Caribbean aisle",
  "African, Caribbean or Asian markets",
  "African, Caribbean \\(in Jamaica[^)]*\\)",
  "Cassava's Journey to Africa[^\\n]*",
  "How Mansa Musa's Caravan Was Fed[^\\n]*",
  "Papaya Seed’s Journey",
  "Somalia's Lost Banana Trade[^\\n]*"
 ]
}
```

**False-positive exclusions:** Excludes the site footer 'Lost & Found Diaspora Kitchen', and shopping tips that list Caribbean/African grocery stores or aisles.

**Borderline matches noted in spot-check:**
- [121] Amasi Without the Cow: A question of belonging, propagation, and empty definitions: Borderline: cassava's American origin is used as an analogy in an essay about definitions.
- [76] Amen and Ashe: What Blessing Words Mean at the Table: Kept: discusses how Yoruba religion and Ase traveled across the Atlantic into the diaspora.

**All matched posts:**
- [0] African Countries: 54 Nations, Five Regions, and the Spice Jar That Tells Them Apart (2009-03-01)
- [1] Bamia na Nazi: Tanzanian Curried Coconut Okra Recipe (2009-03-29)
- [2] Africa's Food Timeline: Old Staples and Newer Crops Like Maize (2009-03-30)
- [5] Nigerian Groundnut Stew with Red Palm Oil: Recipe and Story (2009-05-09)
- [7] Savory Garlic Mashed Breadfruit, the São Tomé Way (2010-07-01)
- [9] Liberian Rice Bread: An Easy Gluten-Free Plantain Loaf (2012-02-16)
- [11] The Cowpea That Feeds West Africa, From Nigeria and Niger to Mauritania (2012-08-01)
- [16] Homemade Groundnut Powder: West Africa's Peanut Pantry Staple (2014-10-01)
- [21] Okra Plant Field Notes: Pods, Flowers and Seeds on One Plant (2015-04-20)
- [23] African Slow Cooker Recipes: A Guide, Plus South African Chutney Chicken (2015-08-01)
- [26] Imbuya Spinach Vegetable Soup (2015-09-01)
- [28] Cow Foot Stew: Africa's Soul Food, From Nigerian Nkwobi to South African Amanqina (2015-12-01)
- [34] Bambara Groundnuts and Peanuts Are Not the Same (2016-09-03)
- [38] Sudanese Moukhbaza: Sweet and Spicy Banana Chili Paste Recipe (2016-11-01)
- [39] Pumpkin in Africa: From Zulu Sweet and Creamy Mashed Pumpkin to Eritrean Pumpkin Stew (2016-11-01)
- [40] The First Banana Tree: An African Folktale and What It Teaches (2016-11-14)
- [61] Kaldou Sea Bream Fish Soup (2018-02-01)
- [71] Kola Nut: Caffeine, West African Customs and Cola's Roots (2019-01-14)
- [76] Amen and Ashe: What Blessing Words Mean at the Table (2019-05-27)
- [80] Somalia's Lost Banana Trade: How a Top Export Fell Apart (2020-09-17)
- [81] Congolese Pondu and Fufu: Cassava Leaf Stew Recipe (2022-06-04)
- [84] Falafel and Hush Puppies: Two Fritters, One African Thread (2023-06-08)
- [88] Cassava's Journey to Africa: The Root That Can Poison or Feed (2023-11-21)
- [89] African Nova Scotian Food Culture: Salt Cod, Chow-Chow and 240 Years of Black Cooking in Canada (2024-12-20)
- [101] How Wire, Cloth and Beads Fed Stanley's Search for Livingstone (2026-01-10)
- [103] How Mansa Musa's Caravan Was Fed: Millet, Salt, Dates and the 60,000 Question (2026-02-19)
- [106] The Fisherwomen of the Dawn: Nigerian Canoe Fishing, Cane Poles and Fish Stews (2026-05-13)
- [108] The Hard History of Zanzibar Cloves, Told by a Swahili Proverb (2026-07-01)
- [118] Domoda: The Gambia's Peanut Stew, From the Shell to the Cook's Pot (2026-12-07)
- [121] Amasi Without the Cow: A question of belonging, propagation, and empty definitions (2026-12-18)

### 6. `land_ecology_and_indigenous_crops`: Land, ecology, climate and indigenous crops

**Definition:** Posts centered on how land, soils, seasons, climate, wild species or indigenous and drought-adapted crops shape what people grow, gather and eat.

**Matched posts:** 16

**Examples:** Chikanda: Zambia's Orchid 'African Polony' Under Threat; Ethiopian White Honey: What Happens When the Flowers Disappear?; What Grows at the Desert’s Edge: Food in Africa’s Drylands; The Farm Terraces of Ethiopia's Konso and Kenya's Marakwet

**Match logic:** A post matches if its title matches a title pattern, OR at least 2 distinct include pattern(s) match. Exclusion phrases are removed before matching.

**Search rules:**

```json
{
 "include_patterns": [
  "\\bbiodiversity\\b",
  "\\becolog(y|ical)\\b(?! respect)",
  "\\bclimate change\\b",
  "\\bdrylands?\\b",
  "\\bterrac(e|es|ing)\\b",
  "\\bconservation\\b",
  "\\bunder threat\\b",
  "\\bendangered\\b",
  "\\bdeforestation\\b",
  "\\bgene bank\\b",
  "\\bindigenous crop\\w*",
  "\\bdesert'?s edge\\b",
  "\\brainy season\\b",
  "\\bsoil fertility\\b",
  "\\bagroforestry\\b",
  "\\bwild (foods?|mushrooms|plants)\\b",
  "\\bhabitat loss\\b",
  "\\bseed bank\\b",
  "\\becological keystone\\b",
  "\\bkeystone ecological\\b"
 ],
 "title_patterns": [
  "drylands",
  "terraces",
  "under threat",
  "flowers disappear",
  "field notes",
  "trellises"
 ],
 "exclude_phrases": [
  "microbial ecology",
  "Florida Fish and Wildlife Conservation Commission[^\\n]*",
  "Annals of Botany"
 ]
}
```

**False-positive exclusions:** Excludes 'microbial ecology' (fermentation science) and regulation/citation names. Needs 2 distinct signals unless the title itself is ecological.

**Borderline matches noted in spot-check:**
- [5] Nigerian Groundnut Stew with Red Palm Oil: Recipe and Story: Borderline: ecology words refer mostly to deforestation from industrial palm oil in Southeast Asia.
- [27] Goliath Frog: The World's Largest Frog, Up to 7 Pounds: Borderline: a wildlife/conservation profile rather than a food post.
- [105] What an Igbo Seed Yam Can Teach Us About Lab-Grown Organs: Borderline: ecological terms come from a seed-bank mention; the post is mainly about sovereignty.

**All matched posts:**
- [5] Nigerian Groundnut Stew with Red Palm Oil: Recipe and Story (2009-05-09)
- [8] Zambian Impwa and Mushroom Soup: Garden Eggs and the Gifts of the Rainy Season (2011-02-01)
- [10] Marula Fruit: Buganu Wine, Elephants and a Royal Festival (2012-03-10)
- [15] She Feeds Africa – The Unseen Majority Who Feed a Continent (2014-06-01)
- [21] Okra Plant Field Notes: Pods, Flowers and Seeds on One Plant (2015-04-20)
- [27] Goliath Frog: The World's Largest Frog, Up to 7 Pounds (2015-09-18)
- [34] Bambara Groundnuts and Peanuts Are Not the Same (2016-09-03)
- [58] Chikanda: Zambia's Orchid 'African Polony' Under Threat (2018-01-16)
- [70] Ethiopian White Honey: What Happens When the Flowers Disappear? (2019-01-01)
- [87] What Grows at the Desert’s Edge: Food in Africa’s Drylands (2023-10-11)
- [91] How Tanzania's Ujamaa Villages Changed Family Food and Farms (2024-12-29)
- [102] The Farm Terraces of Ethiopia's Konso and Kenya's Marakwet (2026-01-23)
- [105] What an Igbo Seed Yam Can Teach Us About Lab-Grown Organs (2026-04-14)
- [111] From Yam Stakes to Space Gardens: What African Trellises Teach (2026-11-01)
- [119] When the Soil Becomes the Enemy: Farming in the Landmine Fields of Angola (2026-12-10)
- [120] Drying Cerasee Leaves for Tea: Field Notes from a Florida Yard (2026-12-14)

### 7. `fermentation_preservation_and_craft`: Fermentation, preservation and craft technique

**Definition:** Posts whose subject is a fermentation, brewing, distilling, pickling, drying or other preservation or craft process and the knowledge behind it.

**Matched posts:** 15

**Examples:** Kisra: Sudan's Fermented Sorghum Flatbread and How to Make It; Zulu Beer Making: Utshwala and the Sorghum Beers of Southern Africa; Preserved Lemons (Msir): How North Africa Makes Them with Salt; Pickled Eggs Are a Love Letter: A Ghanaian Fermentation Folktale

**Match logic:** A post matches if its title matches a title pattern, OR the body+title contains at least 5 include-term hits. Exclusion phrases are removed before matching.

**Search rules:**

```json
{
 "include_patterns": [
  "\\bferment(ation|ed|ing|s)?\\b",
  "\\bbrew(ing|ed|s)?\\b",
  "\\bdistill(ed|ing|ation|eries)\\b",
  "\\bpickl(ed|es|ing)\\b",
  "\\bbrine\\b",
  "\\bsoured\\b",
  "\\bmalt(ed|ing)?\\b",
  "\\bpreserved lemons?\\b"
 ],
 "title_patterns": [
  "ferment",
  "beer",
  "wine",
  "brandy",
  "preserv",
  "pickl",
  "amasi"
 ],
 "exclude_phrases": [
  "cultural preservation purposes",
  "educational and preservation purposes",
  "brew(ed)? (a cup|tea)",
  "cold-brewed",
  "brew(ing)? them",
  "How to Dry Mango Leaves and Brew Them",
  "prepared for brewing",
  "brewed into a tea",
  "Mango Leaf Tea[^\\n]*",
  "part we brew",
  "\\bbrew\\."
 ]
}
```

**False-positive exclusions:** Needs 4+ process mentions or a process word in the title, so a passing 'fermented locust beans' in an ingredient list does not qualify. Excludes 'cultural preservation purposes' boilerplate and tea 'brewing'.

**Borderline matches noted in spot-check:**
- [72] Maggi Cubes: The Swiss Invention That Became African: Kept: contrasts Maggi with fermented locust-bean seasoning and explains alkaline fermentation.

**All matched posts:**
- [9] Liberian Rice Bread: An Easy Gluten-Free Plantain Loaf (2012-02-16)
- [10] Marula Fruit: Buganu Wine, Elephants and a Royal Festival (2012-03-10)
- [22] Mampoer: South Africa's Fiery Fruit Brandy and the Story Behind Its Name (2015-07-01)
- [24] How to Make Banana Beer: Rwanda's Urwagwa and East Africa's Banana Brews (2015-08-01)
- [32] Attiéké Poisson: Côte d'Ivoire's Fish and Fermented Cassava Plate (2016-08-01)
- [36] Kisra: Sudan's Fermented Sorghum Flatbread and How to Make It (2016-09-27)
- [44] Zulu Beer Making: Utshwala and the Sorghum Beers of Southern Africa (2017-07-01)
- [45] What Is Palm Wine? Following It From the Tree to the Cup (2017-07-01)
- [48] Preserved Lemons (Msir): How North Africa Makes Them with Salt (2017-07-19)
- [72] Maggi Cubes: The Swiss Invention That Became African (2019-03-10)
- [74] Ndebele Neck Rings and Sorghum: How Idzila Ties to the Harvest (2019-04-20)
- [86] Pickled Eggs Are a Love Letter: A Ghanaian Fermentation Folktale (2023-07-28)
- [88] Cassava's Journey to Africa: The Root That Can Poison or Feed (2023-11-21)
- [95] The Kitchen Groove: How Rhythm Teaches West African Cooking (2025-09-25)
- [121] Amasi Without the Cow: A question of belonging, propagation, and empty definitions (2026-12-18)

### 8. `ceremony_ritual_hospitality_and_the_sacred`: Ceremony, ritual, hospitality, belief and the sacred

**Definition:** Posts about food in festivals, weddings, funerals, Ramadan, offerings, blessings, hospitality and spiritual or cosmological understandings of food and land.

**Matched posts:** 22

**Examples:** Marula Fruit: Buganu Wine, Elephants and a Royal Festival; Amen and Ashe: What Blessing Words Mean at the Table; Among the Bara, Zebu is for the Special Days, Not the Everyday Pot; Comorian Food: M'tsolola, Pilao and the Grand Marriage Feast

**Match logic:** A post matches if its title matches a title pattern, OR at least 2 distinct include pattern(s) match. Exclusion phrases are removed before matching.

**Search rules:**

```json
{
 "include_patterns": [
  "\\brituals?\\b",
  "\\bceremon(y|ies|ial)\\b",
  "\\bfestivals?\\b",
  "\\bhospitality\\b",
  "\\bteranga\\b",
  "\\bblessings?\\b",
  "\\bsacred\\b",
  "\\bramadan\\b",
  "\\bfunerals?\\b",
  "\\bwedding\\w*",
  "\\bgrand marriage\\b",
  "\\bancestors?\\b",
  "\\bcosmology\\b",
  "\\bguest\\w*",
  "\\biftar\\b",
  "\\bspecial days\\b"
 ],
 "title_patterns": [
  "festival",
  "ramadan",
  "blessing",
  "cosmology",
  "grand marriage",
  "special days",
  "forbidden fruit"
 ],
 "exclude_phrases": [
  "ritual practice from his congo",
  "ritual decoration",
  "ritual dog feasts",
  "holding a festival on her surface",
  "billions of tiny ancestors",
  "rules and rituals",
  "ancestors who understood"
 ]
}
```

**False-positive exclusions:** Needs 2 distinct signals unless the title is ceremonial. 'Ritual' describing body modification or spectacle in the Ota Benga / exhibition posts is excluded.

**Borderline matches noted in spot-check:**
- [115] Cachupa: Cabo Verde's National Corn and Bean Stew, From the Field to the Cook's Pot: Borderline: weddings and guests mentioned in passing.

**All matched posts:**
- [5] Nigerian Groundnut Stew with Red Palm Oil: Recipe and Story (2009-05-09)
- [6] Egyptian Karkaday Hibiscus Tea (2010-02-01)
- [10] Marula Fruit: Buganu Wine, Elephants and a Royal Festival (2012-03-10)
- [17] Inyama Yenkukhu: South African Smothered Chicken with Yellow Rice (2014-11-01)
- [18] Baobab Drinks Across Africa: Bouye, Gongoleez, Mabuyu and an Easy Baobab Juice (2015-03-01)
- [19] Botswana Madombi: Traditional Dumplings Steamed on the Stew (2015-04-01)
- [24] How to Make Banana Beer: Rwanda's Urwagwa and East Africa's Banana Brews (2015-08-01)
- [26] Imbuya Spinach Vegetable Soup (2015-09-01)
- [31] Dagara Cosmology – Tingan, Tenbalu & The Elemental Wheel (2016-07-23)
- [40] The First Banana Tree: An African Folktale and What It Teaches (2016-11-14)
- [44] Zulu Beer Making: Utshwala and the Sorghum Beers of Southern Africa (2017-07-01)
- [46] Senegalese Sombi Sweet Milk Pudding (2017-07-01)
- [59] Senegalese Chicken Vermicelli Recipe (2018-01-29)
- [63] Algerian Lamb Recipe: Lham Lahlou, the Sweet Lamb of Ramadan (2018-03-01)
- [71] Kola Nut: Caffeine, West African Customs and Cola's Roots (2019-01-14)
- [74] Ndebele Neck Rings and Sorghum: How Idzila Ties to the Harvest (2019-04-20)
- [76] Amen and Ashe: What Blessing Words Mean at the Table (2019-05-27)
- [107] How the Forbidden Fruit Story Met African Food Traditions (2026-06-02)
- [113] The Unseen Hands Behind a Cup of Hibiscus Tea (Plus a Bissap Recipe) (2026-11-18)
- [115] Cachupa: Cabo Verde's National Corn and Bean Stew, From the Field to the Cook's Pot (2026-11-28)
- [116] Among the Bara, Zebu is for the Special Days, Not the Everyday Pot (2026-12-01)
- [122] Comorian Food: M'tsolola, Pilao and the Grand Marriage Feast (2026-12-19)

### 9. `scarcity_hunger_and_resilience`: Scarcity, hunger, hardship and resilience

**Definition:** Posts about hunger, famine, drought, poverty or shortage, and the ways people, crops and communities adapt or endure.

**Matched posts:** 11

**Examples:** Survival of the Fattest: The Sculpture About Hunger and Plenty; What Grows at the Desert’s Edge: Food in Africa’s Drylands; Milton Obote, Uganda's Kingdoms and the Meal That Never Came; Cachupa: Cabo Verde's National Corn and Bean Stew, From the Field to the Cook's Pot

**Match logic:** A post matches if its title matches a title pattern, OR at least 2 distinct include pattern(s) match. Exclusion phrases are removed before matching.

**Search rules:**

```json
{
 "include_patterns": [
  "\\bhunger\\b",
  "\\bfamines?\\b",
  "\\bscarcity\\b",
  "\\bfood security\\b",
  "\\bfood insecurity\\b",
  "\\bstarv\\w*",
  "\\bpoverty\\b",
  "\\bresilien\\w*",
  "\\bfamine relief\\b",
  "\\bdrought and famine\\b",
  "\\bhard times\\b",
  "\\bstretch(ed)? (thin|thinner)\\b",
  "\\bplenty\\b"
 ],
 "title_patterns": [
  "hunger",
  "famine",
  "desert",
  "survive"
 ],
 "exclude_phrases": [
  "no surviving record",
  "species survival",
  "hungry hunter",
  "algorithms of survival",
  "patients survive",
  "crops that survive",
  "that survives heat",
  "plenty of salt",
  "climate resilience",
  "agricultural resilience"
 ]
}
```

**False-positive exclusions:** Excludes 'surviving record', species survival, 'hungry hunter' in a folktale, and crops that 'survive drought' as a botanical trait. Needs 2 distinct signals unless the title signals it.

**Borderline matches noted in spot-check:**
- [38] Sudanese Moukhbaza: Sweet and Spicy Banana Chili Paste Recipe: Borderline: 'food security' and 'resilience' appear in analytical side notes.

**All matched posts:**
- [9] Liberian Rice Bread: An Easy Gluten-Free Plantain Loaf (2012-02-16)
- [15] She Feeds Africa – The Unseen Majority Who Feed a Continent (2014-06-01)
- [20] Prison Food at Luzira, Uganda: Posho, Beans and Little Else (2015-04-15)
- [29] Survival of the Fattest: The Sculpture About Hunger and Plenty (2016-05-12)
- [37] The Weight of Firewood: African Women and the Cooking Fire (2016-10-25)
- [38] Sudanese Moukhbaza: Sweet and Spicy Banana Chili Paste Recipe (2016-11-01)
- [87] What Grows at the Desert’s Edge: Food in Africa’s Drylands (2023-10-11)
- [91] How Tanzania's Ujamaa Villages Changed Family Food and Farms (2024-12-29)
- [97] Milton Obote, Uganda's Kingdoms and the Meal That Never Came (2025-11-04)
- [102] The Farm Terraces of Ethiopia's Konso and Kenya's Marakwet (2026-01-23)
- [115] Cachupa: Cabo Verde's National Corn and Bean Stew, From the Field to the Cook's Pot (2026-11-28)

### 10. `oral_tradition_memory_names_and_language`: Oral tradition, memory, storytelling, names and language

**Definition:** Posts that carry food knowledge in words: folktales, proverbs, oral tradition, personal and family memory, and sustained attention to what foods are called, food vocabulary, and how food categories are defined.

**Matched posts:** 17

**Examples:** The First Banana Tree: An African Folktale and What It Teaches; Ten African Food Proverbs and the Wisdom They Carry; African River Turtle Soup, and the Florida Stew I Grew Up Eating; Indigenous Names and Knowledge of Cocoyam (Taro) in Africa

**Match logic:** A post matches if it satisfies EITHER component rule.

**Search rules:**

```json
{
 "oral_memory_storytelling": {
  "include": [
   "\\bfolktales?\\b",
   "\\bfolklore\\b",
   "\\bproverbs?\\b",
   "\\boral (tradition|history|histories)\\b",
   "\\bstorytelling\\b",
   "\\bgrew up\\b",
   "\\bchildhood\\b",
   "\\bmemor(y|ies) of people\\b",
   "\\bfamily memory\\b",
   "\\bI grew up\\b",
   "\\bmy (mother|mom|dad|father|grandfather)\\b",
   "\\bmemories of people who knew\\b"
  ],
  "title_patterns": [
   "folktale",
   "proverb",
   "grew up"
  ],
  "min_distinct": 2,
  "exclude_phrases": [
   "Explore More African Culture",
   "Folktales from across Africa",
   "Traditional African proverbs about food and community",
   "African Folktales • African Proverbs[^\\n]*",
   "Folklore Archives",
   "mostly legend",
   "village where he grew up"
  ]
 },
 "names_language_definitions": {
  "include": [
   "\\bvocabulary\\b",
   "\\bindigenous names\\b",
   "\\bdozens of names\\b",
   "\\bcountless names\\b",
   "\\blocal names\\b",
   "\\bdefinition\\w*",
   "\\bnamed after\\b",
   "\\btakes its name\\b",
   "\\bthe name comes from\\b",
   "\\bnames that have changed\\b",
   "\\bcultural categories\\b",
   "\\bempty definitions\\b",
   "\\bmeaning\\b.{0,30}\\bword",
   "\\bdictionary\\b"
  ],
  "title_patterns": [
   "names",
   "vocabulary",
   "definitions",
   "what blessing words mean"
  ],
  "min_distinct": 2,
  "exclude_phrases": [
   "official definition"
  ]
 }
}
```

**False-positive exclusions:** Excludes navigation link lists ('Folktales from across Africa') and archive names. Needs 2 distinct signals unless the title is a folktale/proverb/memory post. 'Story' in a title alone is accepted only through title_patterns with caution—see review. 'Called X in Yoruba' style glosses appear in most posts and are NOT search terms; only sustained attention to naming, vocabulary or definition counts.

**All matched posts:**
- [27] Goliath Frog: The World's Largest Frog, Up to 7 Pounds (2015-09-18)
- [40] The First Banana Tree: An African Folktale and What It Teaches (2016-11-14)
- [52] Ota Benga's Food Story: From the Congo Forest to New York (2017-10-03)
- [55] Learn Southern Africa Braai Vocabulary (2017-12-01)
- [60] Ten African Food Proverbs and the Wisdom They Carry (2018-02-01)
- [67] African River Turtle Soup, and the Florida Stew I Grew Up Eating (2018-09-20)
- [76] Amen and Ashe: What Blessing Words Mean at the Table (2019-05-27)
- [79] Agege Bread Recipe: Lagos's Soft, Sweet Street Loaf (2020-05-16)
- [84] Falafel and Hush Puppies: Two Fritters, One African Thread (2023-06-08)
- [86] Pickled Eggs Are a Love Letter: A Ghanaian Fermentation Folktale (2023-07-28)
- [106] The Fisherwomen of the Dawn: Nigerian Canoe Fishing, Cane Poles and Fish Stews (2026-05-13)
- [108] The Hard History of Zanzibar Cloves, Told by a Swahili Proverb (2026-07-01)
- [110] Indigenous Names and Knowledge of Cocoyam (Taro) in Africa (2026-10-01)
- [115] Cachupa: Cabo Verde's National Corn and Bean Stew, From the Field to the Cook's Pot (2026-11-28)
- [118] Domoda: The Gambia's Peanut Stew, From the Shell to the Cook's Pot (2026-12-07)
- [121] Amasi Without the Cow: A question of belonging, propagation, and empty definitions (2026-12-18)
- [122] Comorian Food: M'tsolola, Pilao and the Grand Marriage Feast (2026-12-19)

### 11. `discarded_devalued_and_resourceful_foods`: Discarded, devalued and resourceful foods

**Definition:** Posts that reclaim parts others throw away—seeds, leaves, offal, feet, plants dismissed as weeds—or celebrate cooking that wastes nothing.

**Matched posts:** 7

**Examples:** From Waste to Taste: The Papaya Seed’s Journey to a Peppery Tea; Cow Foot Stew: Africa's Soul Food, From Nigerian Nkwobi to South African Amanqina; Amaranth Greens: How African Cooks Prepare This 'Weed'; Cooking Vegetable Leaves: Carrot Tops, Beet Greens and More

**Match logic:** A post matches if its title matches a title pattern, OR at least 1 distinct include pattern(s) match. Exclusion phrases are removed before matching.

**Search rules:**

```json
{
 "include_patterns": [
  "\\bfrom waste to taste\\b",
  "\\bdiscard(ed)? the small\\b",
  "\\bseeds? (are|is) (the part )?often discarded\\b",
  "\\btypically discarded\\b",
  "\\bthrown (away|out|in the trash)\\b",
  "\\bthrow away\\b",
  "\\bthrow(n)? (them )?in the trash\\b",
  "\\bcast aside\\b",
  "\\bwaste nothing\\b",
  "\\boffal\\b",
  "\\bweed or a food\\b",
  "\\b'weed'\\b",
  "\\b\\\"weed\\\"\\b",
  "\\bweed'? of north american\\b",
  "\\bpart often discarded\\b",
  "\\bkitchen(s)? throw away\\b"
 ],
 "title_patterns": [
  "waste to taste",
  "weed",
  "cow foot",
  "chicken feet",
  "liver"
 ],
 "exclude_phrases": [
  "trash fire",
  "Americans throw away what Africans eat\\.\\\" The truth",
  "From Waste to Taste: The Papaya Seed[^\\n]*is another[^\\n]*",
  "throw away any that are moldy[^\\n]*",
  "throw away any that are moldy"
 ]
}
```

**False-positive exclusions:** Recipe safety steps ('discard the batch', 'discard the pulp', 'discard clippings', 'throw out anything moldy') are NOT search terms. Title words for offal dishes count.

**All matched posts:**
- [4] From Waste to Taste: The Papaya Seed’s Journey to a Peppery Tea (2009-04-24)
- [26] Imbuya Spinach Vegetable Soup (2015-09-01)
- [28] Cow Foot Stew: Africa's Soul Food, From Nigerian Nkwobi to South African Amanqina (2015-12-01)
- [43] How to Clean and Cook Chicken Feet, Step by Step (2017-02-11)
- [47] Egyptian Liver (Kibda) Recipe, Seared in Shea Butter (2017-07-09)
- [66] Amaranth Greens: How African Cooks Prepare This 'Weed' (2018-04-29)
- [90] Cooking Vegetable Leaves: Carrot Tops, Beet Greens and More (2024-12-24)

### 12. `health_illness_healing_and_care`: Health, illness, healing and food as care

**Definition:** Posts where health, illness, disability, medicine or recovery is central: medicinal plants, feeding the sick, disability and food access, or harm from remedies.

**Matched posts:** 6

**Examples:** Traditional African Herbal Medicine and HIV: What the Science Says; Medicinal Tree Barks of West Africa: Old Remedies, New Risks; How Polio Survivors in Kano, Nigeria Struggle to Reach Food; What Do You Feed Someone With Ebola? Inside the Acute Care and Recovery Diet

**Match logic:** A post matches if its title matches a title pattern, OR at least 2 distinct include pattern(s) match. Exclusion phrases are removed before matching.

**Search rules:**

```json
{
 "include_patterns": [
  "\\bmedicinal\\b",
  "\\bherbal medicine\\b",
  "\\bremed(y|ies)\\b",
  "\\bpatients?\\b",
  "\\bebola\\b",
  "\\bpolio\\b",
  "\\bhiv\\b",
  "\\baids\\b",
  "\\bsnakebites?\\b",
  "\\bdisabilit\\w*",
  "\\bdisabled\\b",
  "\\boral hygiene\\b",
  "\\bhealing\\b",
  "\\btreatment units?\\b",
  "\\brecovery diet\\b",
  "\\bconvalesc\\w*"
 ],
 "title_patterns": [
  "medicine",
  "medicinal",
  "ebola",
  "polio",
  "snakebite",
  "hiv",
  "health"
 ],
 "exclude_phrases": [
  "No claims regarding safety, medicinal use[^\\n]*",
  "No medicinal or nutritional claims[^\\n]*",
  "Animal and Plant Health Inspection",
  "Medicinal/Traditional Uses",
  "Traditional medicine: Treatment",
  "Medicinal teas",
  "Traditional medicine:"
 ]
}
```

**False-positive exclusions:** Excludes disclaimer lines ('No medicinal claims are made') and agency names. Nutrition-facts mentions alone do not qualify; needs 2 distinct signals unless the title is about health.

**All matched posts:**
- [31] Dagara Cosmology – Tingan, Tenbalu & The Elemental Wheel (2016-07-23)
- [50] Traditional African Herbal Medicine and HIV: What the Science Says (2017-09-01)
- [53] How Snakebites Threaten African Farmers and Their Harvests (2017-10-14)
- [96] Medicinal Tree Barks of West Africa: Old Remedies, New Risks (2025-10-03)
- [99] How Polio Survivors in Kano, Nigeria Struggle to Reach Food (2025-11-26)
- [112] What Do You Feed Someone With Ebola? Inside the Acute Care and Recovery Diet (2026-11-08)

### 13. `power_colonialism_institutions_and_access`: Power over food: colonialism, slavery, conflict and institutions

**Definition:** Posts about how power decides what people eat: colonial rule, the slave trade and plantations, war and landmines, prisons, state policy, peacekeeping and aid, and the institutions that control access to food.

**Matched posts:** 15

**Examples:** Prison Food at Luzira, Uganda: Posho, Beans and Little Else; How UN Peacekeeping Changes What African Families Eat; The Hard History of Zanzibar Cloves, Told by a Swahili Proverb; When the Soil Becomes the Enemy: Farming in the Landmine Fields of Angola

**Match logic:** A post matches if it satisfies EITHER component rule (each component needs 2 distinct signals unless its title signals it).

**Search rules:**

```json
{
 "colonial_and_slavery": {
  "include": [
   "\\bcolonial(ism| rule| farm| control| expansion| era| africa| models| transplantation| voyages| or foreign)?\\b",
   "\\bslavery\\b",
   "\\benslaved\\b",
   "\\bslave (trade|ships?|market)\\b",
   "\\bplantations? worked\\b",
   "\\bforced labou?r\\b",
   "\\bcongo free state\\b",
   "\\bextractive\\b"
  ],
  "title_patterns": [],
  "min_distinct": 2,
  "exclude_phrases": [
   "microbial colonization",
   "colonization by yeasts",
   "aztec empire",
   "mali empire",
   "commercial plantations",
   "rubber plantations",
   "rarely plantation-grown",
   "main plantations",
   "banana plantations"
  ]
 },
 "conflict_institutions_access": {
  "include": [
   "\\bcivil war\\b",
   "\\bprison\\w*",
   "\\bincarcerat\\w*",
   "\\bcarceral\\b",
   "\\blandmines?\\b",
   "\\bpeacekeep\\w*",
   "\\bdisplacement\\b",
   "\\bdisplaced\\b",
   "\\bujamaa\\b",
   "\\bvillagization\\b",
   "\\bfood access\\b",
   "\\bhumanitarian\\b",
   "\\brefugees?\\b",
   "\\briot\\w*",
   "\\bprotest march\\b",
   "\\bstate policy\\b",
   "\\bfood aid\\b"
  ],
  "title_patterns": [
   "prison",
   "landmine",
   "peacekeeping",
   "ujamaa",
   "displacement",
   "reach food",
   "rice shock"
  ],
  "min_distinct": 2,
  "exclude_phrases": [
   "pretoria central prison, was renamed[^\\n]*",
   "Related Reading\\s*\\n(\\s*\\n)?[^\\n]*\\n[^\\n]*\\n[^\\n]*",
   "Polio and Food Access History",
   "Related stories[\\s\\S]{0,400}",
   "displacement/conflict settings"
  ]
 }
}
```

**False-positive exclusions:** Excludes 'colonization' in the microbial sense (kisra), African empires (Mali, Aztec), and neutral 'plantations' as farm type. Requires 2 distinct signals so a single passing mention does not qualify. Needs 2 distinct signals unless the title signals it; avoids incidental mentions of war or the state. Also excludes 'Related Reading' link lists and cross-references such as 'Related stories ... displacement'.

**Borderline matches noted in spot-check:**
- [89] African Nova Scotian Food Culture: Salt Cod, Chow-Chow and 240 Years of Black Cooking in Canada: Borderline: prison and refugees appear in the history of Africville and Black settlement.
- [31] Dagara Cosmology – Tingan, Tenbalu & The Elemental Wheel: Borderline: one contrast with 'extractive, colonial models of land use'.

**All matched posts:**
- [20] Prison Food at Luzira, Uganda: Posho, Beans and Little Else (2015-04-15)
- [23] African Slow Cooker Recipes: A Guide, Plus South African Chutney Chicken (2015-08-01)
- [30] The Rice Shock: When a 1979 Price Rise Turned Deadly in Liberia (2016-07-17)
- [31] Dagara Cosmology – Tingan, Tenbalu & The Elemental Wheel (2016-07-23)
- [37] The Weight of Firewood: African Women and the Cooking Fire (2016-10-25)
- [42] Sarah Baartman: The Food Story the Records Left Out (2016-12-24)
- [52] Ota Benga's Food Story: From the Congo Forest to New York (2017-10-03)
- [84] Falafel and Hush Puppies: Two Fritters, One African Thread (2023-06-08)
- [89] African Nova Scotian Food Culture: Salt Cod, Chow-Chow and 240 Years of Black Cooking in Canada (2024-12-20)
- [91] How Tanzania's Ujamaa Villages Changed Family Food and Farms (2024-12-29)
- [98] How UN Peacekeeping Changes What African Families Eat (2025-11-18)
- [99] How Polio Survivors in Kano, Nigeria Struggle to Reach Food (2025-11-26)
- [108] The Hard History of Zanzibar Cloves, Told by a Swahili Proverb (2026-07-01)
- [118] Domoda: The Gambia's Peanut Stew, From the Shell to the Cook's Pot (2026-12-07)
- [119] When the Soil Becomes the Enemy: Farming in the Landmine Fields of Angola (2026-12-10)

### 14. `food_sovereignty_seeds_and_ownership`: Food sovereignty, seeds and who owns food

**Definition:** Posts asking who controls seeds, crops, definitions or production—seed saving, propagation, patents, cooperatives and a community's freedom to reproduce its food.

**Matched posts:** 4

**Examples:** Bambara Groundnuts and Peanuts Are Not the Same; What an Igbo Seed Yam Can Teach Us About Lab-Grown Organs; Amasi Without the Cow: A question of belonging, propagation, and empty definitions; Dagara Cosmology – Tingan, Tenbalu & The Elemental Wheel

**Match logic:** A post matches if its title matches a title pattern, OR at least 2 distinct include pattern(s) match. Exclusion phrases are removed before matching.

**Search rules:**

```json
{
 "include_patterns": [
  "\\b(food|seed) sovereignty\\b",
  "\\bseed sav\\w*",
  "\\bpatent\\w*",
  "\\bproprietary\\b",
  "\\bpropagation test\\b",
  "\\bprecision fermentation\\b",
  "\\blab-grown\\b",
  "\\bwho owns\\b",
  "\\bseed yam\\b",
  "\\bcommunity seed bank\\b",
  "\\bbelonging\\b",
  "\\bwho fills an empty definition\\b"
 ],
 "title_patterns": [
  "sovereignty",
  "seed yam",
  "belonging",
  "propagation"
 ],
 "exclude_phrases": [
  "propagation for cultivated",
  "propagation, ecological ethics"
 ]
}
```

**False-positive exclusions:** Needs 2 distinct signals unless the title signals it. Botanical notes on how bananas propagate are excluded.

**All matched posts:**
- [31] Dagara Cosmology – Tingan, Tenbalu & The Elemental Wheel (2016-07-23)
- [34] Bambara Groundnuts and Peanuts Are Not the Same (2016-09-03)
- [105] What an Igbo Seed Yam Can Teach Us About Lab-Grown Organs (2026-04-14)
- [121] Amasi Without the Cow: A question of belonging, propagation, and empty definitions (2026-12-18)

## Findings

- The largest theme is trade, migration and diaspora (30 posts): following crops and dishes across oceans is one of Ivy's most consistent habits.
- Ceremony, ritual and hospitality (22) is also large, often inside recipe posts (Ramadan, weddings, funerals, festivals).
- The 'missing' humanistic fields are real and distinct: sensory/embodied knowledge (14), archival absence and the unseen (12), and representation/spectacle (9).
- Women's labor (15) and power over food (15) recur across recipes and essays alike.
- Food sovereignty and ownership is small (4) but concentrated in her newest, most theoretical essays (seed yam, amasi).
- Discarded and devalued foods (7) is a compact, distinctive thread: papaya seeds, amaranth 'weed', carrot tops, cow foot, chicken feet, liver.
- Later posts (2025-2026) carry more of the humanistic themes; many early recipe posts carry few.

## Questions for Ivy

- Do the 14 themes match how you see your work, and are any names wrong?
- Should the two merged themes be split (colonial/slavery vs institutions/conflict; oral tradition vs names/language)?
- Should the 24 untagged recipe/technique posts get a fallback tag?
- Are there themes you expected that are missing, such as markets and food economies, or kitchen tools and fuel?
