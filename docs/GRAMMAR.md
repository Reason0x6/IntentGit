# Intent Description Language grammar

The PoC accepts UTF-8 files ending in `.intent`.

```ebnf
intent-file   = "intent", identifier, "{", { statement }, "}" ;
statement     = summary | owns | requires | forbids | evidence | metadata ;
summary       = "summary", string, ";" ;
owns          = "owns", string-list, ";" ;
requires      = "requires", predicate, ";" ;
forbids       = "forbids", predicate, ";" ;
evidence      = "evidence", predicate, ";" ;
metadata      = "meta", identifier, "=", string, ";" ;
predicate     = identifier, "(", [ string, { ",", string } ], ")" ;
string-list   = "[", [ string, { ",", string } ], "]" ;
identifier    = letter, { letter | digit | "_" | "-" | "." } ;
string        = JSON-compatible quoted string ;
```

Comments begin with `#` outside a string and continue to the end of the line.

## Built-in predicates

| Predicate | Meaning | Dependencies |
|---|---|---|
| `file_exists(path)` | Path names an existing regular file | The named path |
| `contains(path, text)` | File contains the exact UTF-8 text | The named path |
| `not_contains(path, text)` | File does not contain exact text | The named path |
| `glob_exists(pattern)` | One or more repository files match | Current matching file set and contents |
| `test(path)` | Evidence file exists | The named path |
| `git_clean()` | Git porcelain status is empty | Git index and worktree state |

`forbids P(...)` succeeds exactly when predicate `P(...)` evaluates false.
