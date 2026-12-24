# Historical transformation proposals

The 12 dataset folders contain proposal analyses, example prompts, schemas and
sample outputs reviewed in September 2026. These files are historical research
material, not production configuration. Keep their contents unchanged so the
historical audit
and its recorded checksums remain interpretable.

The current execution scope is the [10 active datasets — Table 10/11](../docs/dataset-scope.md).
Out-of-scope proposal navigation is in [Archived datasets](../docs/archive-datasets.md).
The historical folder count above is not a batch run list.

Production prompts and schema are defined in
[`profiles.py`](../src/vietraglab/transformations/profiles.py); validation runs in
[`validation.py`](../src/vietraglab/transformations/validation.py). Follow the
[transformation contract](../docs/Corpus_Transformations.md) for execution.
Do not feed these proposal schemas to the production runner.
