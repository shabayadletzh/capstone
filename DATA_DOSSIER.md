# Data dossier: what we use, why, and proof

Prepared 8 December 2026. Every number below was pulled straight from the UN Comtrade API
(comtradeapi.un.org) or checked against an official document, and the source is named next to it.
Files are in `data/cases/`. The script `scripts/pull_comtrade_cases.py` re-pulls everything.

---

## 1. The short answer

**We use one source: UN Comtrade.** Nothing else is needed for the three cases.

- For each flow we take the **UAE's own import records** whenever the UAE published them at the
  detail we need. They cover every partner, including countries that do not report (like Iran).
- Only where the UAE did not publish do we take the **supplier's own export record** of the same
  flow ("mirror" data). That is still Comtrade, just the other side of the same shipment.
- For the candidate substitutes we use **each country's exports to the world**, also from Comtrade.

**We drop** BACI, Eurostat, SIPRI and BaTIS for this design. Reasons in section 2.

---

## 2. Why one source, and why not the others

**UN Comtrade is the original.** It is the UN's official database of trade statistics. Each year
nearly 200 countries submit their trade statistics to the UN Statistics Division, by product and
partner, and Comtrade stores them as reported (CBS library guide to UN Comtrade, and the UN Comtrade
data explorer: data "reported by statistical authorities of close to 200 countries or areas",
"compiled on a customs basis"). UN Comtrade collects from the official national body, usually
customs or the statistics office (World Bank Data Blog on Comtrade).

**BACI is built from Comtrade.** CEPII's own BACI page: "BACI relies on data from the United
Nations Statistical Division (Comtrade dataset)." When both sides report a flow, BACI removes
freight from the import value and averages the two reports, weighting by how reliable each
country is (CEPII BACI methodology page, and Gaulier and Zignago 2010). So BACI is not a second
source. It is Comtrade, cleaned. For our cases it also hides which side a number comes from,
and that matters (see section 6, Iran).

**Eurostat Comext is the EU countries' own customs data.** It is "based on data provided by the
statistical agencies of the EU member states" (EUI library guide). The same national agencies
report to Comtrade. So for EU suppliers it repeats Comtrade, in euros and in a different product
list (CN8). Nothing in the three cases needs it.

**SIPRI and BaTIS** answer other questions (arms, services). They are out of scope for this design.

**What this means for the professor's comment.** We are not working with four datasets that
derive from one. We work with Comtrade only, and we state for every number which country's
customs office reported it.

---

## 3. What exists: who reports what, and when

Checked with Comtrade's data-availability endpoint (`getDA`), December 2026.

| Reporter | Annual data | Monthly data |
| --- | --- | --- |
| UAE | 1991-93, 1999-2023 (none for 2024-25) | Jan-Jun 2010, Jan-Sep 2011, Jan 2017-Dec 2019 only |
| Iran | 1997-2006, 2010-11, 2013-2023 | none (3 months in 2010) |
| Japan | 1988-2025 | Jan 2010-Oct 2026 |
| China | 1992-2025 | Jan 2010-Dec 2024 |
| Korea | 1988-2025 | from Jan 2013 |
| India | 1988-2025 | Jan 2011-Aug 2026 |
| USA | 1991-2025 | Jan 2010-Aug 2026 |
| Saudi Arabia | 1991-2025 | Jan 2015-Apr 2026 |
| Ukraine | 1996-2024 | Jan 2010-Sep 2025 |
| Russia | 1996-2021 | Jan 2013-Dec 2021 |

**The key find.** The UAE published monthly imports by partner and product for exactly
January 2017 to December 2019. That window covers the 2018 Iran sanctions. So for Iran we have
the importer's own monthly records, covering every supplier, including Iran itself (which does
not report monthly).

---

## 4. Quality of the UAE's own records

**"Unspecified" imports (chapter 99).** Some years the UAE booked a large part of its imports
under chapter 99, with no product. Share of UAE-reported imports (Comtrade, our audit file
`audit/audit_uae_reported_unspecified_share.csv`, re-checked for 2016-2019 this week):

| 2008 | 2009 | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 12% | 26% | 29% | 22% | 4% | 37% | 37% | 36% | 30% | 2.4% | 0% | 0% | 0% | 15% | 11% | 17% |

**Correction to what we said before.** We said the gap was a 2013-16 problem. It is wider: 2009-11
and 2021-23 are also affected. The clean years are 2012 and 2017-2020. The Iran (2017-19) and
China (2019 base year) cases sit in clean years. Japan (2010-11) does not, see below.

**Other limits found this week:**
- The UAE's 2010 annual file goes down to 4 digits only (asking for 6 digits returns nothing).
  Its 2011 monthly file is also 4-digit. So the Japan case is at 4 digits.
- The UAE's monthly file for Jan-Jun 2010 is incomplete: about $1.3-2.0bn a month, against about
  $12-15bn a month in 2011. We do not use those six months.
- **October 2017 is broken in the UAE's monthly file.** It shows $43.7bn of imports, about twice a
  normal month ($20-25bn), and Iran's figure doubles too. The 2017 months add up to $295.5bn
  against the UAE's annual $257.7bn. The 2018 months add up to $244.6bn (annual $244.7bn) and the
  2019 months to $288.4bn (annual $288.4bn), so only 2017 is off. We leave October 2017 out.
- The UAE reports in the HS version of the year: HS2007 for 2010-11, HS2012 in Jan 2017, HS2017
  from Feb 2017. Our 6-digit codes for Iran exist in both HS2012 and HS2017.

---

## 5. The three cases: dates, windows, products

### Dates (official sources)

| Case | Date | What happened | Source |
| --- | --- | --- | --- |
| Iran | 8 May 2018 | US leaves the nuclear deal, wind-down periods start | OFAC FAQs, issued 8 May 2018 |
| Iran | 7 Aug 2018 | Sanctions on "graphite, raw, or semi-finished metals such as aluminum and steel" come back | OFAC FAQ 606 |
| Iran | 5 Nov 2018 | Remaining sanctions (energy, shipping, banking) come back | OFAC final rule, 5 Nov 2018 |
| Iran | 8 May 2019 | Executive Order 13871 on Iran's iron, steel, aluminium and copper sectors | Federal Register 84 FR 20761 |
| Japan | 11 Mar 2011 | Tohoku earthquake and tsunami | (date as commonly recorded) |
| China | 23 Jan 2020 | Wuhan and other Hubei cities locked down | Wikipedia "Hubei lockdown", AP timeline |
| China | late Jan to 10 Feb 2020 | Lunar New Year holiday extended in major manufacturing provinces, factories told not to reopen before 10 Feb | Fortune, 31 Jan and 18 Feb 2020 |

Note on Iran and food: US law excepts sales of food, medicine and agricultural goods **to** Iran
(OFAC FAQ 297, 637). It says nothing special about Iran's food **exports**. So we should not
say Iran's food sales were "exempt". What we can say is that metals were named in the
sanctions and food was not.

### Windows we use

| Case | Before | Shock | After | Why |
| --- | --- | --- | --- | --- |
| Iran | Jan 2017-Apr 2018, without Oct 2017 (15 months) | May-Oct 2018 left out (wind-down) | Nov 2018-Dec 2019 (14 months) | Whole UAE monthly window, clean years |
| Japan | Jan-Feb 2011 (March is mixed) | Apr-Jun 2011 | Jul-Sep 2011 | UAE monthly file stops in Sep 2011 |
| China | 2019 monthly, and Dec 2019, Jan, Mar, Apr 2020 as nearby months | Feb 2020 | Mar-Apr 2020 | Before the rest of the world locked down |

### Product rule (same for all three)

In the year before the shock, take every product where the hit supplier had **at least 20% of
UAE import value**, leave out fuels (HS 27) and gold and jewellery (HS 71), and keep the **top 10
by the supplier's value**. Shares come from the UAE's own annual records. Full list with numbers:
`data/cases/case_products.csv`.

- **Iran (2017, 6 digits):** semi-finished steel 720711 (86%, $416m), zinc (87%), lead (67%),
  vegetables (32%), liquorice extract (78%), pistachios (61%), hot-rolled coils (32%),
  watermelons (51%), other semi-finished steel 720719 (39%), gypsum (77%).
- **Japan (2010, 4 digits):** cars 8703 (46%, $3.4bn), car parts (44%), trucks (39%), tyres
  (34%), bulldozers and excavators (40%), seamless tubes (24%), radio and phone transmitters
  (25%), buses (38%), large welded pipes (27%), hydraulic turbines (86%). These shares are likely
  too high, because 29% of UAE imports in 2010 were "unspecified", which shrinks the totals.
- **China (2019, 6 digits):** phones 851712 (58%, $10.6bn), laptops (89%), network equipment
  (64%), headphones (91%), phone parts (79%), computer units (48%), game consoles (99%), solar
  cells (90%), valves (27%), seamless line pipe (80%).

### Candidate substitutes (rule)

For each product, every country with **at least 1% of world exports** on average in the three
years before, and exports in at least 2 of those 3 years (Comtrade, each reporter's exports to
the World). The hit supplier and the UAE are left out. Then split: "existing" if it already sold
at least $100k of the product to the UAE in the year before, "new" if not. Iran's pools are in
`data/cases/iran2018_candidates.txt` (6 to 24 candidates per product).

Why a size floor: with no floor, 170-200 countries "export" a typical product, many only tiny
re-exports. With 1% of world exports, 12-21 countries remain (tested on hot-rolled steel, rice and
steel bars, 2015-17).

---

## 6. First results (description only, not causal)

### Iran 2018 (UAE's own monthly records, all suppliers)
File: `data/cases/iran2018_pre_post_summary.csv` (monthly averages, before vs after).

- **Semi-finished steel (720711 and 720719 together):** Iran fell from $45.2m a month to $2.9m.
  Other suppliers rose from $6.4m to $35.1m. So 68% of the lost value was replaced (72% of the
  lost tonnes). The biggest gainers in 720711: Ukraine (already a supplier), Bahrain (below the
  1% world-export floor for 720711), Russia and Kazakhstan (both new to the UAE).
- **All five metal products:** Iran lost $49.2m a month, others gained $34.2m, 70% replaced.
- **Zinc:** Iran went to zero, 32% of the value replaced. **Liquorice extract:** 12%.
- **Food (vegetables, pistachios, watermelons):** Iran did not lose. $5.8m a month before,
  $6.2m after. So there was nothing to replace.
- **Timing:** Iran's sales of the 10 products stayed high until Oct 2018, fell to $7m in
  Dec 2018, and ran at $4-22m a month in 2019.
- These averages leave out October 2017 (see section 4). With it, the steel figure was 55%.

So within one shock, products named in the sanctions collapsed and others did not. That is a
natural comparison inside the Iran case.

### Japan 2011 (UAE's own monthly records, 4 digits, Jan-Sep 2011)
File: `data/cases/japan2011_uae_monthly_2011.csv`.

- **Cars:** Japan $240m (Jan), $270m (Feb), $362m (Mar), then $145m, $148m, $112m (Apr-Jun),
  back to $257m, $274m, $266m (Jul-Sep). Against Jan-Feb, Apr-Jun is about 47% lower.
- **Others did not fill the gap:** Korea about $30-50m a month throughout, the US about
  $75-130m, Germany about $50-135m. No supplier jumped in April-June.
- **Trucks:** Japan fell from about $31-34m (Jan-Feb) to $13-17m (Apr-Jun). Thailand was
  already a big truck supplier ($25-39m a month) and rose a little.
- So for Japan the UAE waited. The supplier came back within about four months.

### China Feb 2020 (China's own export records to the UAE, monthly)
File: `data/cases/china2020_china_reported_exports_to_uae_monthly.csv`.

- **All goods:** Feb 2020 was 0.33 of the nearby months (Dec 2019, Jan, Mar, Apr 2020). In 2019,
  February was 0.62 of its nearby months (Lunar New Year is always in Jan-Feb). Against Feb 2019,
  Feb 2020 was 0.59.
- **By product, Feb 2020 vs nearby months:** phones 0.51, laptops 0.28, network equipment 0.66,
  valves 0.14, solar cells 0.13, seamless pipe 0.40.
- **Recovery:** March 2020 was back to 0.82 of the nearby average for all goods.

---

## 7. Rechecks of numbers we used before

| What we said before | Source then | What the UAE's own records say | Comment |
| --- | --- | --- | --- |
| Iran had 71% of semi-finished steel (7207), then 11% | BACI, 4 digits | 86% of 720711 in 2017, and $0 by Q1 2019 | Same story, sharper at 6 digits |
| Iran's exports to the UAE: $3.79bn (2017), $5.80bn (2018), $1.97bn (2019) | BACI | $1.85bn, $5.04bn, $1.24bn | BACI is higher because it also uses Iran's own export reports. Example: BACI shows $394m of cyclic hydrocarbons (2902) from Iran, which the UAE's records do not show at all |
| Japan had 38% of cars in 2010 | BACI | 46% | The UAE figure is likely too high (29% unspecified in 2010) |
| Japan's car shipments fell 74% in Apr-May 2011 | Japan's monthly export records | About 47% lower (Apr-Jun vs Jan-Feb) in the UAE's records | Different side and different baseline. Use one and say which |
| China Feb 2020 was a third of nearby months | China's export records | 0.33 | Confirmed |
| "Gap" in 2013-16 only | Our audit | Also 2009-11 and 2021-23 | Corrected above |

The general lesson: **the two sides of the same flow can differ a lot**, so every number we show
should say whose customs reported it.

---

## 8. Open points for Adilet and Sultan

1. **Japan at 4 digits only.** If we want 6 digits (small cars, specific trucks), we need Japan's
   own export records for 2010-12 (available monthly). Then we mix sides, and we must say so.
2. **The full pull, all goods.** `scripts/pull_comtrade_all_goods.py` (double-click
   `run_comtrade_pull.bat` on Windows) pulls everything the hit supplier sold to the UAE, the UAE's
   totals for every product and by partner, and China's own monthly records, with no products
   picked in advance. It checks every block against Comtrade's own total (`pull_log.csv`). The
   10-product files in `data/cases/` were a first look. Redo the selection on the full data.
3. **Who replaced China.** The UAE has no monthly records for 2020. Options: its annual 2019 vs
   2020 records (all suppliers, but 2020 is a COVID year everywhere), or other suppliers' monthly
   export records (but Vietnam, a likely phone replacer, needs checking).
4. **Bahrain in Iran's steel.** Bahrain gained $5.3m a month but is below the 1% world-export floor.
   Could be real (Bahrain has steel plants) or rerouting. Worth a look.
5. **Value vs tonnes.** Both are in the files. Show both, as in the pig iron example.

---

## 9. Files

| File | What it is |
| --- | --- |
| `data/cases/case_products.csv` | The 30 products (10 per case), with shares and source |
| `data/cases/iran2018_pre_post_summary.csv` | Iran case: monthly averages before and after, value and tonnes |
| `data/cases/iran2018_candidates.txt` | Candidate substitutes per Iran product |
| `data/cases/japan2011_uae_monthly_2011.csv` | Japan case: UAE monthly imports by main supplier, Jan-Sep 2011 |
| `data/cases/china2020_china_reported_exports_to_uae_monthly.csv` | China case: China's monthly exports to the UAE, Jan 2019-Apr 2020 |
| `data/cases/china2020_uae_annual_summary.csv` | China case: the UAE's own annual records 2019-21, China's share and top gainers |
| `scripts/pull_comtrade_cases.py` | Re-pulls the 10-product case files from the Comtrade API (no key needed) |
| `scripts/pull_comtrade_all_goods.py`, `run_comtrade_pull.bat` | Pulls all goods for the three cases, with completeness checks |

## Sources
- UN Comtrade API and data-availability endpoint: https://comtradeapi.un.org
- UN Comtrade data explorer, about the data: https://comtrade.un.org/labs/data-explorer/About.html
- World Bank Data Blog, "The essential role of UN Comtrade in trade data"
- CEPII, BACI methodology: https://cepii.fr/CEPII/en/bdd_modele/bdd_modele_item.asp?id=37
- Gaulier and Zignago (2010), BACI, CEPII Working Paper 2010-23
- EUI library guide to Comext: https://www.eui.eu/Research/Library/ResearchGuides/Economics/Statistics/DataPortal/ComExt
- OFAC FAQ 606 (7 Aug 2018 sanctions): https://ofac.treasury.gov/faqs/606
- OFAC FAQs on the 2018 wind-down: https://ofac.treasury.gov/media/16676/download
- Executive Order 13871, 84 FR 20761: https://ofac.treasury.gov/media/14146/download
- OFAC FAQ 297 and 637 (food and medicine exceptions)
- Hubei lockdown dates: https://wikiwand.com/en/articles/Hubei_lockdown
- Fortune, "China factories coronavirus", 18 Feb 2020, and Fortune, 31 Jan 2020
