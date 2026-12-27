# Repository indexing and retrieval benchmark — preliminary, 2026-12-27

This is an initial operating and retrieval smoke test, not an acceptance benchmark. The three source snapshots are included in `.tools/evaluation-fixtures/`; the Next.js snapshot contains only files present in the local sparse checkout. Their measured counts and commit IDs are recorded here.

## Frozen inputs

| Fixture | Commit | Scope used in this run |
|---|---|---|
| ripgrep | `496a9db8afade4e21334133af92fabff15f7cf4e` | Public checkout, depth 1; Rust-heavy source tree |
| FastAPI | `a2041abbd9a840b67d3e0567852ac548303bbdde` | Public checkout, depth 1; Python project |
| Next.js | `323db031ba0e13d87bc9f62eb231b3084ca49462` | Sparse checkout of `packages/next`, `packages/create-next-app`, `packages/next-codemod`, and `packages/next-env` |

Tools: sqry v33.0.1 Windows x64 release and Codebase Memory MCP v0.13.0. sqry's release archive and the `sqry`, `sqry-mcp`, `sqryd`, and `sqry-lsp` executable SHA-256 values matched the upstream release manifest. The separate GitHub artifact attestation was downloaded but not verified because GitHub CLI was not authenticated. Index builds used four sqry threads. This note does not record a controlled CPU/RAM environment, so timings are local observations, not cross-machine performance claims.

## Index coverage and build time

| Fixture | sqry: files, nodes, canonical edges, time | Codebase Memory: files, nodes, edges, time | Coverage notes |
|---|---:|---:|---|
| ripgrep | 108; 44,123; 55,334; 7.72 s | 176; 5,038; 25,307; 29.43 s | sqry corpus: Rust 105, shell 2, Ruby 1. CBM includes a broader file set and reported 4 partial parses (shell completions) and 85 unresolved calls. |
| FastAPI | 1,263; 85,292; 85,862; 23.43 s | 3,067; 34,687; 92,843; 72.81 s | sqry corpus: Python 1,246, plus HTML/shell and other languages. CBM reported no partial parses and 106 unresolved calls; 236 files were skipped as assets. |
| Next.js sparse | 2,457; 255,802; 208,599; 82.99 s | 3,713; 77,663; 469,490; 120.22 s | sqry corpus: TypeScript 2,018, JavaScript 371, CSS 35, plus other languages. CBM reported 16 partial parses and 1,504 unresolved calls; 58 files were skipped as assets. |

Counts are tool-specific and are not directly comparable: sqry indexes parser-supported source structures and typed graph relationships; CBM covers more repository files and produces a different graph. Do not infer that a larger node/edge count means better retrieval. sqry sampled peak working set was 154.9 MiB on FastAPI and 429.1 MiB on sparse Next.js. The 100 ms sampler missed the short ripgrep process, so no ripgrep peak is reported. Memory was not measured for CBM in a controlled, comparable run.

sqry emitted a warning on Next.js that 4,351 import nodes lacked an enclosing scope, and logged two file parse failures: `packages/next/src/lib/metadata/types/alternative-urls-types.ts` exceeded recursion depth 100; `packages/next/src/next-devtools/dev-overlay/components/errors/error-overlay-layout/error-overlay-layout.stories.tsx` failed with “module missing name”. It also warned that parsing `packages/next/src/server/app-render/app-render.tsx` took 2.02 seconds. These are concrete coverage gaps, not cosmetic output.

## Retrieval evaluation

The 21-case expected-evidence draft is in [`repository-questions-v0.1.json`](repository-questions-v0.1.json). It covers symbol lookup, config, request/search flows, errors, middleware/security, tests and impact-related callers across three language ecosystems. Its 38 expected file paths exist in the frozen checkouts. The draft has not had independent human review, and it specifies paths/anchors rather than exact accepted line spans.

For each natural-language question, Codebase Memory BM25 and semantic search were run separately with a 50-result request. Results were deduplicated by source path before ranking. `hit@k` means at least one expected file appears in the top `k` distinct files. `expected-file recall@10` is the fraction of expected files found in the first 10 distinct files. MRR@50 uses the rank of the first expected file within the 50-result window. These metrics evaluate retrieval only; no generated answer, citation correctness or claim support was scored.

| Mode | Hit@5 | Hit@10 | Mean expected-file recall@10 | MRR@50 |
|---|---:|---:|---:|---:|
| CBM BM25 | 11/21 (52.4%) | 14/21 (66.7%) | 50.0% | 0.342 |
| CBM semantic | 1/21 (4.8%) | 3/21 (14.3%) | 9.5% | 0.024 |

| Fixture | BM25 hit@10 | Semantic hit@10 |
|---|---:|---:|
| ripgrep | 6/7 (85.7%) | 3/7 (42.9%) |
| FastAPI | 5/7 (71.4%) | 0/7 |
| Next.js sparse | 3/7 (42.9%) | 0/7 |

| Fixture | BM25 expected-file recall@10 | Semantic expected-file recall@10 |
|---|---:|---:|
| ripgrep | 78.6% | 28.6% |
| FastAPI | 50.0% | 0.0% |
| Next.js sparse | 21.4% | 0.0% |

The complete result is bundled at `.tools/evaluation-fixtures/retrieval-results-v0.1.json` and also summarized here. Rerun it with `python scripts/score_retrieval.py`; use `--case-limit 1` for a quick smoke check that writes a separate output. The full local pass took about 133 seconds and made no hosted model calls. The poor semantic retrieval result means it must stay experimental for these fixtures. BM25 is stronger here but still misses expected paths, especially in the larger Next.js snapshot. Do not treat these early path-hit scores as a universal ranking: query wording and expected paths need review, and sqry structural queries were tested separately rather than scored on this set.

## Diagnostic structural probes

| Probe | Observed result | What it tells us |
|---|---|---|
| FastAPI: `kind:method AND name:include_router AND lang:python` | sqry returned both definitions: `fastapi/applications.py:1563` and `fastapi/routing.py:3640` (11 ms). | Structured symbol lookup is precise for this known symbol. |
| FastAPI: `callers:include_router AND lang:python`, `--limit 5` | sqry returned five call sites from 136 candidates in 38 ms. | The relation query is useful, but consumers need a bounded result and relevance review. |
| Next.js: `name:handleRequest AND lang:typescript`, `--limit 5` | sqry returned five of 15 matches, including `packages/next/src/server/base-server.ts:893` and `:902`; other results included test and turbo-trace code. | Name-only lookup spans unrelated symbols and test helpers; qualify by kind/path or inspect evidence before answering. |
| sqry MCP: `sqry_query` with `kind:method name:include_router` and an explicit FastAPI workspace root | The MCP server returned both definitions, with file, line, kind, and qualified name (458 ms). | The direct MCP stdio tool call works. The planner tool uses its own whitespace-based grammar; adding CLI-style `AND` or `lang:` produces a parser error. |
| sqry MCP: `hierarchical_search` with `kind:method AND name:include_router AND lang:python` and the same workspace root | The tool returned the two expected files. | Use `hierarchical_search` or the CLI for the core grammar. Keep query language specific to the selected sqry tool. |
| FastAPI semantic question about application/router inclusion | CBM's first five results were mostly tests rather than the primary implementation. | Natural-language semantic lookup alone can miss the defining code. |
| Next.js natural-language question about request middleware/router handling | CBM ranked unrelated compiled/vendor JavaScript ahead of the expected server implementation. Exact lexical `BaseServer handleRequest` search ranked `base-server.ts` and `router-server.ts` near the top. | Search mode and exact identifiers matter; semantic retrieval needs relevance scoring and source filtering. |

Open Engine now caps CBM semantic JSON rows to the requested `open-engine search --limit` and reports truncation. The CLI and dashboard both apply the cap. This bounds the data returned to a downstream agent, but CBM still performs its own retrieval at the requested limit and no ranking improvement is implied.

## Current decision

- Keep sqry as the leading Windows-native structural-search candidate: its exact symbol and caller probes were fast and concrete, but language-specific parse failures and relation accuracy still need checking.
- Keep Codebase Memory for the current broad repository/semantic tooling while the fixed benchmark is built. The evidence does not yet show whether CBM's broader corpus or sqry's structural graph gives better task outcomes, or whether operating both is worth the additional disk, memory and maintenance.
- Keep ripgrep as the zero-index exact-search baseline/fallback. It is not a call graph or repository knowledge layer.
- Do not route answers through embeddings alone. Return exact/structural evidence with path and lines, label incomplete graph coverage, and fall back to lexical search when semantic results look noisy.
- For sqry MCP calls, choose the right grammar: `sqry_query` is planner syntax; `hierarchical_search` and the CLI use the core query syntax with `AND` and `lang:`. The direct stdio call was validated with an explicit workspace root.
- Do not select SatoriDB or another vector store from this test: the sidecar that owns SatoriDB is not in this workspace.

## Missing acceptance evidence

1. Independently review and refine the 21-question draft's expected anchors into accepted source spans. Add cross-application/business/bug evidence cases when representative repositories and evidence sources are available.
2. Score both tools and ripgrep on the same questions: top-k evidence recall/precision, citation correctness, unsupported answer rate and query latency.
3. Change representative files and verify incremental invalidation, index freshness, restart/recovery and rebuild consistency.
4. Measure disk growth and peak RAM under the same sampler and machine conditions. Record CPU/OS details.
5. Repeat on the user's actual application monorepo and its docs/issues/PR evidence when that checkout is available. Check separately whether dynamic/business behavior needs verified human notes.
6. Run an isolated AO coding task with MCP evidence before deciding the daily workflow. Benchmark local model task classes on the RTX 5070 / 32 GB target system; this build machine is not the stated inference target.
