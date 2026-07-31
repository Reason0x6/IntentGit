# Publishing checklist

1. Replace every `your-name` placeholder in `README.md` and `pyproject.toml`.
2. Create a public GitHub repository named `intentgit`.
3. Push the full repository and enable GitHub Discussions.
4. Add topics: `git`, `static-analysis`, `requirements-engineering`, `traceability`, `developer-tools`, `incremental-computation`.
5. Create a `v0.1.0` release and attach the source archive and white-paper PDF.
6. Enable branch protection and require the CI workflow.
7. Add screenshots or a short terminal recording showing the second check becoming a cache hit.
8. Clearly label it a PoC; invite counterexamples to the dependency-completeness and correctness model.

## Suggested launch copy

### Show HN title

`Show HN: IntentGit – compiler-style, incremental checks for why code exists`

### One-paragraph description

IntentGit is a deterministic proof of concept for intent-oriented version control. It stores machine-readable intent beside a Git repository, runs explicit requirements and prohibitions, and caches each result using the rule plus hashes of every declared dependency. The included paper focuses on making checks scale with the changed dependency set rather than repository size, and on the correctness condition required for safe cache reuse.
