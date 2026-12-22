# Citation and attribution audit

**22 December 2026** · [Annotated references](REFERENCES.md) · [Data sources and reuse](README.md#data-sources-and-attributions) · [Aid withdrawal tour](https://jltobias.github.io/JupyterLite-Geography-of-Knowledge-and-Power-Age-of-AI/storymap/#tour=Withdrawal)

The atlas has **422 distinct reference keys**. Every key used in the 82 stops, six notebooks, StoryMap resources and project documentation resolves to an entry in the bibliography. The README reproduces the citations from that bibliography. The audit also checked the two companion maps, source files, photographs, clips, illustrations and software notices.

## Evidence and attribution

| Material | What the review established |
| --- | --- |
| [Reading paths](content/reading-paths.json) | All 185 readings link back to the [184-entry starting collection](content/source-review.csv) and appear in the atlas. Those counts describe the original literature review. Newer records have their own bibliography keys. |
| [DOIs](REFERENCES.md) | Checked 199 distinct identifiers against Crossref metadata and two against DataCite, including [Hallock](REFERENCES.md#H01) and [the Impact Tracker](REFERENCES.md#A50). Compared title, first-author and date information where available. Journal issue years can differ from first online publication. The atlas retains the cited edition or issue year. |
| [Impact Tracker](content/withdrawal.json) | Matched all eight IDs and detail URLs to the 1,090-row release of 18 August 2026. [The tour notes](REFERENCES.md#the-geography-of-aid-withdrawal-knowledge-loss-and-shifting-power) identify shared testimony, differences between reporting and publication dates, and limits on geographic inference. The atlas supplies its own summaries. It distributes selected metadata and links. |
| [Foreign assistance](REFERENCES.md#G06) and [life expectancy](REFERENCES.md#G03) | The bundled extracts match all 24 fiscal years and 156 country-year observations in their respective selections from the pinned sources. The series omit later years. The tour rounds Mozambique’s FY2024 disbursements of $545,814,349 to $545.8 million. |
| Reported services | Checked the Mozambique testing account against [UNAIDS](REFERENCES.md#A06) and the provincial treatment comparison against [amfAR, p. 2](REFERENCES.md#A32). Compared [PEPFAR guidance](REFERENCES.md#A27) with [field interviews](REFERENCES.md#A28). The five sites that stopped reporting had previously counted 930 clients. Their later care remains unknown. |
| Map and media sources | The inventory covers 61 collection images and three clips. All 62 Wikimedia Commons records carried CC0 notices. The Met marks its [tablet](REFERENCES.md#M01) and [railway photograph](REFERENCES.md#M15) public domain under its Open Access policy. Each stop has an original illustrated guide and silent video. [Artwork and software credits](REFERENCES.md#software-artwork-and-design) identify the map, icon and portrait sources. |
| Software | Compared the installed Python notices with the build requirements. The [browser supplement](assets/frontend-notices.txt) identifies package versions for 127 empty licence-text fields in the main JupyterLite manifest and two in the kernel manifest. It also covers five book components. For json-schema-merge-allof 0.8.1 the supplement identifies the MIT template and the author credit used to complete the notice. |

## Corrections

- Added publication, dataset and record-level credits for the [four field reports](REFERENCES.md#A51), plus [Wikidata](REFERENCES.md#G08) and [GeoNames](REFERENCES.md#G11) coordinate sources. The five stops that use the tracker carry the dataset attribution in their downloadable CSVs, illustrations and videos.
- Credited [Eshete and colleagues](REFERENCES.md#A21) in the allocation exercise, [Tung and colleagues](REFERENCES.md#I22) in the Cambodia calculation, the [Togo study](REFERENCES.md#I06) in the scenarios lesson and [CNN](REFERENCES.md#A16) beside the external video.
- Refined the author credits for [Menezes Vigas Oliveira](REFERENCES.md#P45) and [Popay and colleagues](REFERENCES.md#B03), added issue information for [Kerasidou](REFERENCES.md#B10) and provided an alternative catalogue link for [Women, Poverty, and AIDS](REFERENCES.md#T16).

## Access and limits

The external review screened 571 distinct targets from the project documents, notebooks and StoryMap, including DOI registry lookups. A successful request alone cannot verify an argument. Some publisher pages required registration, returned a browser challenge or limited requests. The WHO catalogue returned a service error, so [T16](REFERENCES.md#T16) includes a second record for the same edition. Access to the Gapminder workbook was restricted during the automated check. The data comparison used the pinned public CSV.

The review checked source identities, reuse notices, selected numerical claims and the links from each resource to its evidence. It did not independently reproduce every study, verify every sentence against full text or establish rights over third-party works linked from the atlas.

## Repeat the checks

After installing the [build requirements](requirements.txt), run `python scripts/build.py` and `python scripts/check.py`. The local checks cover citation keys, the tour order and record links, generated credits, media coverage, software notice coverage and site links. With Playwright and Chromium installed, `python scripts/test_tabs.py` exercises the five tabs, tour navigation and CSV attribution.

To compare the data extracts with their upstream files, run `python scripts/extract_aid.py --check` and `python scripts/extract_life.py --check`. To check the selected tracker entries, save the [v1.0 archive](https://www.theaidreport.us/s/the-aid-report-impact-tracker-v10-2026-08-18.zip) as `_build/aid-archive-v10.zip` and run `python scripts/check.py --tracker _build/aid-archive-v10.zip`. This checks the CSV digest and compares each ID and URL. Publisher access and bibliographic interpretation still require separate review.
