# Local context benchmark

Run `python -B .\tests\benchmark.py` from the package directory. Four fixtures cover a greenfield TSV viewer, a date parsing regression, an invoice report, and Japanese story localization. The baseline reads all nine bundled skills and their Markdown references. On-demand reads the task's skill and, for the TSV viewer, the UI skill. Selective deduplication keeps one copy of each repeated reference. COMPACT uses a prewritten shorter response with the same fixture facts.

Input and output token counts are estimates using UTF-8 bytes divided by four, rounded per segment. Latency is the median wall-clock time for 20 sets of four assembly operations, including file reads. Coverage measures whether each fixture's active instructions and unique reference objects remain present in the selected payload. This is a local assembly benchmark. It did not measure native model quality, model speed, API usage, or LLMLingua model performance.

| Profile | Input est. | Output est. | Total est. | Median ms per 4 tasks | Coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 25128 | 130 | 25258 | 14.57 | 4/4 |
| On-demand skills | 6819 | 130 | 6949 | 2.60 | 4/4 |
| Compact response | 25128 | 54 | 25182 | 14.59 | 4/4 |
| Selective deduplication | 24990 | 130 | 25120 | 20.76 | 4/4 |
| Combined | 6681 | 54 | 6735 | 4.43 | 4/4 |

Recorded on Windows with Python 3.12.10. Differences reflect the fixture mix and chosen guidance sizes.
