# Technical interview preparation

Use the following as factual talking points, not as claims of production impact. Explain only customer-specific motivations you personally remember and are authorized to discuss.

**Problem:** Repeated telecom alarms can overwhelm investigation workflows. An offline grouping method exposes recurring temporal associations for engineers to inspect.

**Why graphs?** A composite identifier is a node, and repeated temporal proximity is represented as a weighted edge. Graphs make relationships and connected components explicit without requiring incident labels for discovery.

**How are edges computed?** Normalize and clean the alarm data; construct 30-second activity windows; calculate support over all windows; for supported identifiers active together, accumulate a gap-sensitive weight using the latest creation timestamps. Explain the 30/60-second thresholds and why duration-sensitive weights are not incident counts.

**Why Louvain and spectral clustering?** Louvain proposes graph communities using a resolution search and modularity fallback. Spectral clustering then explores subdivisions of sufficiently large communities using adjacency-derived representations and silhouette scores. Final connected partitions protect connectivity. This is the implemented design; do not claim superiority without a comparative evaluation.

**What is delivered?** One Excel workbook per discovered group with alarm counts, event time ranges, coverage and configuration. It is an exploratory report, not automated root-cause attribution.

**What did cleanup change?** Added a golden baseline, 95 automated tests, pinned dependency environment, safer Excel writing, configuration validation, logs, synthetic scenarios, evaluation and CI. The core discovery modules and original example configuration/data remain byte-identical to the historical commit.

**What did evaluation reveal?** The clean synthetic case recovers the planted memberships perfectly. The noisy overlapping case has 26.47% pairwise precision and 100% recall, with 50 false-positive pairs. The original 72-row example has 24 reported events at 100% pattern coverage; that is not a labeled clustering accuracy metric. The largest benchmark handled 9,996 records in a median 15.985 seconds with a fixed six-node graph.

**What would you improve next?** First obtain authorized, representative data and incident-level feedback. Then compare candidate scoring and grouping approaches, evaluate noise handling, and profile varying time spans and graph sizes. Avoid treating synthetic-only optimization as proof of operational improvement.
