# Contributing

1. Open an issue describing the rule, command, or correctness property.
2. Add tests before or with implementation changes.
3. Keep built-in predicates deterministic and side-effect free.
4. Document each predicate's dependencies so incremental invalidation remains sound.
5. Run `python -m pytest -q` before submitting a pull request.

New predicates must define:

- accepted argument arity and types;
- the complete set of files or repository state they read;
- deterministic evaluation semantics;
- failure diagnostics;
- tests for pass, fail, cache hit, and invalidation.
