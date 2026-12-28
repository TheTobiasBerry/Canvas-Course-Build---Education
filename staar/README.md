# STAAR data guide

Use [STAAR.xlsx](STAAR.xlsx) to filter by topic or item. The CSV files support direct review in GitHub. All figures come from the existing course analysis and frequency audits. They have not been independently re-scored.

## Recent statewide results

[Items](statewide/items.csv) contains 256 unique spring items from 2023 through 2026, 64 per year. Use the year and question number together. The URL column opens a TEA rationale. The [annual table](statewide/years.csv) links to the Texas Test Archive sources used by the original analysis.

[Five per unit](statewide/five-per-unit.csv) lists 55 items selected for low full-credit rates. These are a subset of the item table. See also [unit](statewide/units.csv), [format](statewide/formats.csv) and [TEKS](statewide/teks.csv) summaries. Unit placements and focus labels are instructional judgments. Unit URL fragments refer to the course dashboard.

Full and partial rates use rounded statewide percentages including retesters. Zero is estimated by subtracting both from 100%. A dash in the source partial column counted as zero. Each item contributes equally. These are neither passing rates nor percentages of total available points.

## Historical evidence

- [336 older item results](history/statewide-2018-23.csv) cover 2018, 2019, 2021, 2022 and 2023. **2023 overlaps the recent table.** Use the recent table for 2023 when combining series. Historic rates use decimal fractions, so 0.60 means 60%. Preserve the response-format notes.
- [Topic trends](history/topic-trends.csv) preserves the historic audit’s matched sample. [Question evidence](history/evidence.csv) preserves the earlier linkage review through 2025. An unscored row is missing evidence, not 0% correct. Use the recent series for statewide performance in 2023–26.
- [Audited chart index](history/chart-index.csv) contains 881 marked topic/year cells and 909 topic appearances from 2013–26. A question may support several topics. Do not interpret these counts as unique test items. No 2020 administration appears and 2027 is blank. The 2024 chart has limited coverage.
- [Link audit](history/link-audit.csv) records unresolved mappings. Its checks describe the original archive. [Page inventory](history/page-inventory.csv) identifies 732 original image files by path and checksum. Paths are references only. The public copy omits the original question screenshots, private links and commercial chart PDF. Use the TEA links in the recent table.
- [Early](history/early-chart.csv), [later](history/earlier-chart.csv) and [aligned](history/aligned.csv) chart snapshots preserve source grids for comparison. These versions overlap. Use the audited index for counts.
- [Review resources](review/) are classroom practice, separate from released test evidence. Their legacy unit numbering may differ from the current course. Review answer keys before assigning.

The workbook and CSVs intentionally exclude local performance, mixed-population difficulty scores, school calendars and student information.
