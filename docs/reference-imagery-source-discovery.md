# Historical reference imagery: source-discovery findings

Date: 3 December 2026. Scope approved by “yes go with it”: official-source
metadata research only. **Source routes checked; exact AOI scene availability
remains unverified.** This is not a completed imagery inventory or label review.

## Result and recommendation

Prioritise **NRSC Bhoonidhi archive discovery** for independently acquired detailed
Indian imagery, with Airbus as a possible licensed alternative. Do not purchase,
download, provision credentials or contact a provider without further authority.
Neither route has yet supplied exact dated asset IDs for the study footprint in
January–March 2018, 2020, 2022 and 2024. No source has passed the reference gate.

The [reference-validation protocol](reference-label-validation-protocol.md) still
applies. Catalogue metadata cannot prove cloud-free coverage or interpretation
quality. The proposed 60-transition pilot has not been sampled or executed.

## Official-source findings

| Route | Verified at documentation level | Unresolved or unsuitable for the immediate claim |
|---|---|---|
| NRSC Bhoonidhi | Official archive and browse/order service. Official user-manual search extract says catalogue browsing does not require login. NRSC distinguishes open and priced products; finer-than-5 m orders are routed to NSIL | Interactive catalogue did not expose spatial search results through this browsing interface. Exact sensor, acquisition dates, footprints, cloud, product rights and price for our AOI remain unknown. This is an interface limitation, not a demonstrated authentication failure |
| NRSC Bhuvan | NRSC describes detailed imagery for visualisation and free Resourcesat AWiFS/LISS-III downloads at 56 m/23.5 m with time lag | Viewing a detailed layer does not establish downloadable historical reference scenes, dates or permission to redistribute. These free coarser products are not automatically adequate |
| Airbus OneAtlas | Official documentation describes Pléiades 50 cm/SPOT 1.5 m archives and authenticated archive search | No authenticated query made. No AOI scene IDs, rights or quote obtained. Provider-wide archive dates are not local coverage evidence |
| Planet NICFI Asia basemaps | Earth Engine catalogue describes a publisher dataset for non-commercial tropical-forest-related use. Planet guide describes six-month archive mosaics through August 2020, followed by monthly monitoring mosaics | Project eligibility, current access and AOI coverage not verified. Six-month mosaics do not establish January–March endpoint timing; forest-purpose terms cannot be assumed to cover this urban study. Not selected as a free universal fallback |
| Google Earth historical imagery | Official help describes dates and date ranges, including multi-date imagery | Exact local dates/resolution and permitted reference derivation/export not verified. No imagery scraped or exported; not an approved automated download route |
| USGS Landsat Collection 2 | Official surface-reflectance documentation establishes 30 m resolution and unrestricted Landsat product use | Independent sensor, but not automatically sufficient for mixed 500 m cells near a ten-point threshold. No AOI scene query or image read performed. Candidate corroboration, not certified reference |
| Existing Sentinel-2/Dynamic World | Existing project evidence remains preserved | Shared sensor/data lineage: useful consistency checks, not a new independent ground-truth source. No new download needed merely to duplicate existing imagery |

## What is not established

No per-year scene count, cloud-free coverage fraction, image byte total, acquisition
date list, purchase price, or reference-label accuracy was measured. In particular,
**“not verified” must not be reported as “zero scenes”**. No geographic facts or
neighbourhood availability were inferred from generic provider descriptions.

## Concrete gate to unblock scene discovery

Use Bhoonidhi's official browse/order catalogue to search the pinned study footprint
and each January 1–April 1 exclusive window separately. An interactive browser
capable of operating that catalogue is required; the current text browsing tool
only returned the application shell. Do not reverse-engineer undocumented APIs or
claim a query ran. If authenticated provider access is later chosen, use approved
credential handling; never paste a key into chat or a URL.

Required catalogue export or lawful metadata record for each candidate:

- Provider, catalogue/asset ID, sensor and product level.
- Acquisition timestamp or full mosaic time range, footprint and CRS.
- Resolution, available cloud/quality indicators and processing date.
- Product size where supplied, access requirements and exact licence/usage terms.
- AOI overlap and endpoint-window qualification, computed on Modal only when
  actual catalogue records and pinned geometry are approved for processing.

No imagery order or transfer follows automatically. Once these metadata exist,
present a separate bounded Modal proposal: pinned inputs, payload sizes/caps,
readback overhead, output namespace, runtime/cost and create-only safeguards.
If no independent reference meets dates/rights/resolution requirements, report that
constraint and obtain a decision on narrower consistency-only claims. Do not
quietly certify the labels or resume Phase 8 training.

## Actual activity and errors

Public metadata/documentation browsing only: **zero Modal jobs, zero B2 access,
zero raster payload downloads, zero model fits**. Local documentation updated;
no Git staging, commit, push, delete or data overwrite.

An initial Airbus authentication-document URL and one Bhoonidhi manual URL could
not be opened. The failures were reported during work; other official search
extracts/documentation were used with the limits above. No protected access was
bypassed, no catalogue execution error retried, and no account was created.
Public page/PDF response overhead is not metered by the browsing tool; “zero
raster payload” is not a claim of zero internet traffic. Image/licence and human
review costs remain unknown; no complete-study cost estimate is justified yet.

## Source links checked

- [Bhoonidhi official home](https://bhoonidhi.nrsc.gov.in/bhoonidhi/home.html),
  [browse/order application](https://bhoonidhi.nrsc.gov.in/bhoonidhi/index.html),
  [official user manual](https://bhoonidhi.nrsc.gov.in/bhoonidhi_resources/help/docs/Bhoonidhi_ISROEOHub_UserManual_V2.0.pdf)
  (manual search extract accessible; direct PDF open failed).
- [NRSC archive ordering procedure](https://www.nrsc.gov.in/nrscnew/archive_order_procedure.php?lang_code=en).
- [NRSC Bhuvan satellite-data services](https://www.nrsc.gov.in/nrscnew/Services_Bhuvan_SatelliteDataServices.php).
- [Airbus archive satellite documentation](https://api.oneatlas.airbus.com/faq/oneatlas-data/our-satellites/),
  [archive search tutorial](https://api.oneatlas.airbus.com/api-catalog-v2/oad-ppo-archives/tutorials/),
  [authentication](https://api.oneatlas.airbus.com/getting-started/authentication/).
- [NICFI Asia catalogue](https://developers.google.com/earth-engine/datasets/catalog/projects_planet-nicfi_assets_basemaps_asia),
  [Planet user guide](https://assets.planet.com/docs/NICFI_User_Guide_EN.pdf).
- [Google Earth imagery dates](https://support.google.com/earth/answer/6327779).
- [USGS Landsat surface reflectance](https://www.usgs.gov/landsat-missions/landsat-collection-2-surface-reflectance).
