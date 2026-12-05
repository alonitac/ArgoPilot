# Judgment log

Entries record where a coding agent suggested something and what I decided.

## 1. Test database: file vs in-memory

- **Suggested:** a temporary SQLite file per test run, reseeded before each test.
- **Decided:** in-memory SQLite (`sqlite://`) with `StaticPool`.
- **Why:** on this machine every commit to a file-backed SQLite database took about 4 seconds (disk fsync). The 41 tests went from minutes to about 1 second. The app code is the same; only the URL differs.

## 2. Unknown farm on plot create

- **Suggested:** `404 NOT_FOUND`, since the farm is a missing resource.
- **Decided:** `422 VALIDATION` ("Unknown farm"), the same as an unknown crop, soil, or emitter.
- **Why:** the farm id is a field in the request body, not the URL. The spec sets `404` for unknown ids in the path, and says nothing about body references. Treating every unknown body reference the same keeps the rule simple.

## 3. Wrong method on a catalogue route

- **Suggested:** the codes in the spec are the only four; a 405 has no fitting code.
- **Decided:** `405` with `code: VALIDATION`.
- **Why:** the spec requires a stable `code` on every error and lists only four. I picked the closest one rather than add a fifth code the spec does not define. Open to change if the spec owner wants a different code.
