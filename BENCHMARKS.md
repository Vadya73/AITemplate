# AITemplate 4.0 measurements

Local Windows run with Python 3.14 and .NET SDK 10.0.103. The comparison checkout was 3.1.0 at `8929e29`. Use the [evaluation guide](Docs/agent-rules/EVALUATION.md) to repeat the measurements on your own machine.

## CLI startup and lookup

25 alternating runs per command and checkout, including Python startup. Both template indexes had four documentation records and no C# symbols. The architecture query matched a document. The impact query had no mapped paths.

| Command | 3.1 median | 4.0 median | Change | 3.1 p95 | 4.0 p95 |
|---|---:|---:|---:|---:|---:|
| `context Architecture` | 94.2 ms | 95.5 ms | +1.4% | 121.4 ms | 118.0 ms |
| `impact Scripts/agent.py` | 95.2 ms | 100.1 ms | +5.2% | 116.5 ms | 114.0 ms |

Both medians stayed within the 10% regression threshold. These runs say little about large-index search latency.

## C# symbol scanner

Single sequential timings for synthetic files with a class and ten methods each. All columns use the 4.0 scanner. The edited result matched a fresh scan byte for byte.

| Files | Create cache | Reuse cache | One edit | Uncached after edit |
|---:|---:|---:|---:|---:|
| 100 | 19.7 ms | 16.5 ms | 18.0 ms | 21.8 ms |
| 1,000 | 166 ms | 135 ms | 134 ms | 130 ms |
| 10,000 | 1,644 ms | 1,147 ms | 1,206 ms | 1,416 ms |

The 10,000-file edit reused 9,999 entries. The cache occupied 5.84 MB. Every file was still read for hashing. Cache creation costs time and the 1,000-file run showed no speedup. These timings exclude Markdown rendering, project builds and the Unity Editor.

## Optional Roslyn provider

Two separate `callers` invocations on a small trusted C# library took 4.63 s and 4.30 s, including workspace loading. Peak helper working set was about 161 MB per invocation, excluding child processes. Prefer an existing IDE session for repeated queries. The ordinary commands above never launched Roslyn.

## Scope of evidence

The 25 agent tasks are evaluation fixtures. No model success rate, token savings, Unity runtime performance or production-project speedup has been established by these measurements.
