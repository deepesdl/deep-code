## Changes in 0.1.0

- Initial version of deep-code.
- Implemented the publish feature of DeepESDL experiments/workflow as OGC API record 
  and Datasets as an OSC stac collection.

## Changes in 0.1.1

- minor fix to fix nested quotes in f-string in dataset_stac_generator module.

## Changes in 0.1.2

- Support publishing to testing,staging and production repositories of 
  open-science-metadata.
- Implemented new cli command `generate-config` to generate starter templates for 
  config files.

## Changes in 0.1.3

- _Version bump only_; no code or functionality changes. This release was 
  republished to update the package on PyPI.

## Changes in 0.1.4

- Implemented custom rules using xrlint to validate metadata in dataset, which is necessary to 
  generate a STAC collection valid for ESA Open Science Catalog.
- Improved starter templates used for publishing.

## Changes in 0.1.5

- Automatic generation of git-pull redirect from a full GitHub notebook URL which 
  allows users to open the referenced book directly from DeepESDL.
- Introduced build_link_to_jnb method for creating STAC-compatible notebook links with 
  metadata on kernel, environment, and containerization.
- Added originating application platform metadata to generated OGC API records for 
  DeepESDL experiments and workflows.

## Changes in 0.1.6

- Publisher now supports `mode` parameter, This allows more flexible publishing:
  - `"dataset"` → publish dataset only
  - `"workflow"` → publish workflow only
  - `"all"` → publish both (default)

- CLI: the `publish` command now auto-detects dataset vs workflow configs and also accepts 
  --dataset-config / --workflow-config; single-file calls use -m to disambiguate 
  (e.g., deep-code publish workflow.yaml -m workflow).

- Contacts in OGC API records no longer include default or empty fields, only 
  properties explicitly defined in the workflow configuration will now be generated.

- Enhanced GitHub automation to automatically fork synchronize with upstream before 
  committing and opening a PR to ensure branches are always up-to-date.

- Prevented duplicate item and self links when updating base catalogs of workflows and 
  experiments.

## Changes in 0.1.7

- Fixed a bug in build_child_link_to_related_experiment for the publish mode `"all"`.

## Changes in 0.1.8

- Fixed a crash in workflow publishing when `jupyter_notebook_url` is absent in the config.
- Added STAC Item and S3-hosted STAC Catalog generation for Zarr datasets (opt-in via `stac_catalog_s3_root` in dataset config).
- `osc_project` is now a configurable parameter on `OscDatasetStacGenerator` (default: `"deep-earth-system-data-lab"`).
- Publisher automatically creates the OSC project collection and registers it in `projects/catalog.json` when it does not yet exist.

## Changes in 0.1.9

- `jupyter_kernel_info` is now optional in `RecordProperties`; workflow configs without a notebook URL no longer require this field.
- Removed redundant `hasattr` guard for `_last_generator` in `Publisher.publish()`.
- Added automated MkDocs GitHub Pages deployment on release via a dedicated `docs.yml` workflow.
- `osc_themes` values are now automatically lowercased, so `'Land'` and `'LAND'` are treated the same as `'land'`, preventing theme validation failures.
- `collection_id` is now validated to contain no spaces; a clear error is raised with a hint to use hyphens instead.
- `license_type` (dataset) and `properties.license` (workflow) are now mandatory fields; publishing fails immediately with a descriptive error if either is missing.
- Variable catalog `description` now falls back to the title-cased variable ID when neither `description` nor `long_name` attrs are present on the zarr variable, preventing `null` description validation failures.
- Pull requests opened by deep-code now include a "Generated with deep-code" note in the PR description.
- `stac_catalog_s3_root` is now a mandatory field in the dataset config; publishing fails immediately with a descriptive error if it is absent.
- STAC catalog links in the OSC collection now follow the OSC convention: a `via` link to the STAC browser URL and a `child` link to the direct HTTPS catalog URL. The `s3://` URL is converted to HTTPS (AWS virtual-hosted style) to satisfy the `uri-reference` format check in the OSC products schema.
- Added optional `visualisation_link` field to the dataset config; when provided, a `visualisation` link with title `"Dataset visualisation"` is added to the generated OSC collection.
- Added optional `description` field to the dataset config; overrides the `description` attribute from the Zarr store when set.
- Added optional `osc_project_title` field to the dataset config to correctly set the project link title (e.g. `"DeepESDL"`) instead of deriving it from the project ID.
- Fixed `workflow_id` not being normalised (slugified) when stored on `Publisher`, causing spaces in experiment link hrefs and failing `uri-reference` format validation.
- Removed redundant `via` access link from the OSC STAC collection; access is already expressed via typed assets (`zarr-data`, `zarr-consolidated-metadata`) on the STAC item.
- `osc_project` is now omitted from `OscDatasetStacGenerator` when not provided, preserving the callee's default instead of passing `None`.

## Changes in 0.2.0 

- Added the `lint-dataset` CLI command, which checks a Zarr dataset's metadata (dataset `description`, `gcmd_keyword_url` on each data variable) before publishing. This also fixes the `deep-code` CLI in 0.1.9 failing at startup with `ModuleNotFoundError: No module named 'deep_code.cli.lint'`.
- Automatically derives OSC CF parameters from data variable metadata when `cf_params` is not provided.
- Supports temporal coordinates whose names contain `time`.
- The `osc:variables` extension field now contains the variable names used in the cube rather than the `standard_name` values from the data variable attributes.
- Generated project collection now includes required STAC extensions (`osc`, `themes`, `contacts`) and OSC-mandatory fields (`osc:type`, `osc:status`, `themes`, `contacts`) to pass OSC catalog validation.
- Added optional `osc_project_url` field to the dataset config; used as the `via` link in the project collection. Falls back to `documentation_link` if omitted; defaults to the existing DeepESDL project collection when neither is provided.
- `dataset_status` now defaults to `"ongoing"` when not specified in the dataset config.
- Added a new CLI command `generate-prr-collection` that writes a Project Results Repository (PRR) STAC collection as local files, ready for submission to the ESA EarthCODE PRR endpoint. It reuses the dataset config and needs no GitHub credentials or S3 write access. See [PRR collection specification](https://eoresults.esa.int/prr_collection_specifications.html).
- The PRR command produces a self-contained `Collection → Item → Assets` tree: the Item carries the `datacube` extension (`cube:dimensions` / `cube:variables` extracted from the Zarr) with `zarr-data` and `zarr-consolidated-metadata` assets, and the Collection declares the OSC, Scientific, Processing, Themes and CF extensions.
- Added PRR-specific dataset config fields: `osc_initiative` (default `earthcode`), `osc_missions`, `osc_contract_number`, `osc_project_website`, `osc_project_description`, `thumbnail`, `thumbnail_media_type`, `sci_doi`, `sci_citation`, and `prr_output_dir`. Missing PRR-required fields produce a warning rather than a failure.
- `generate-config` templates now document the PRR fields under a dedicated section.
- `stac_catalog_s3_root` is optional again. By default the OSC collection now links to the dataset's collection in PRR (`child` → `https://eoresults.esa.int/stac/collections/{collection_id}`, `via` "Access" → the PRR STAC browser), matching how other PRR-hosted OSC products are linked; nothing is written to S3 and no S3 credentials are needed. PRR ingestion must happen before OSC publishing: publishing fails with a descriptive error if the PRR collection does not exist. Set `stac_catalog_s3_root` to publish and link a deep-code STAC catalog on S3 instead, for datasets not in PRR.
- The S3-hosted STAC item's `zarr-data` and `zarr-consolidated-metadata` assets now point to an absolute Zarr URL: the new optional `access_link` config field, or else the `zarr-data` asset looked up from the dataset's PRR item. Previously the href was relative (`./{dataset_id}`) and resolved to a non-existent path next to the item on S3.
- Fixed the S3-hosted STAC item's `self` link to match the path it is written to (`{stac_catalog_s3_root}/{collection_id}/items/{item_id}.json` instead of `.../{collection_id}/item.json`).
- Renamed the dataset config field `dataset_status` to `osc_status`, now defaulting to `"completed"` (used by both `publish` and `generate-prr-collection`). The old `dataset_status` key is still read as a fallback but logs a deprecation warning; rename it in existing dataset configs.
- `publish` and `generate-prr-collection` now report a clear error when an `items_config` entry is missing `dataset_id` or `item_id` (e.g. `dataset_id is required in items_config entry 0.`), instead of a bare `KeyError`.
- `dataset_id` in `items_config` can now be the `https://` URL of a consolidated Zarr store (e.g. the copy served by PRR), so `publish` works for datasets that are not in a DeepESDL S3 bucket. `publish` no longer computes the Zarr store's file sizes, which it did not use and which required listing every chunk of the store.
- Fixed `publish` crashing with `AttributeError: 'OscDatasetStacGenerator' object has no attribute 'variables_metadata'` when a dataset introduces a variable that has no OSC variable catalog yet. Variable metadata is now extracted once, so missing GCMD keyword URLs are prompted for only once.
- Workflow and experiment records now link to the project given by `osc_project`, instead of always linking to the DeepESDL project.
- Fixed `publish` overwriting upstream OSC catalogs (e.g. `products/catalog.json`) with the stale copies from an out-of-date fork. The fork is now synced with upstream before existing catalogs are read.
- `publish` now updates the existing `self` link of `workflows/catalog.json` and `experiments/catalog.json` in place, instead of moving it to the end of the links list.
- Fixed OSC validation failures when `publish` creates a new project collection:
  - The project's title (`osc_project_title`) is now used verbatim for the project collection and for every link to it (projects catalog, product collection, workflow and experiment records). If the project already exists in OSC, its existing title is used. Before, the title was reformatted differently in each place (e.g. `ARNETLAB` became `Arnetlab`).
  - New optional dataset config field `osc_project_contacts` sets the project collection's contacts. OSC requires a contact with role `technical_officer` and an email; `publish` warns if it is missing.
  - The project collection now has `related` links to its themes and declares the contacts extension v0.1.1, as OSC requires.
- Extra `links` from the workflow config that OSC does not allow on experiment records (`root`, `parent`, `child` or `related` links whose type is not `application/json`) are now added to the workflow record only.

## Changes in 0.2.1 (in progress)

- Migrate to DeepESDL v2 and include the `"file"` data store with `root="bucket"` in the list of checked data stores used for accessing datacubes.