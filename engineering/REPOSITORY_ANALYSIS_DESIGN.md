# Repository Analysis Design (`mutationgate/ingestion.py`)

## Responsibilities
1. **Repository Ingestion:** Accept local checkouts or `https://` Git URLs (50 MB cap).
2. **Approved Repo & Commit Validation (`validate_track1_repository`):**
   - Match `git config --get remote.origin.url` against `APPROVED_TRACK1_REPOS` (`pallets/click`, `colinhacks/zod`, `open-source-parsers/jsoncpp`).
   - Verify `git rev-parse HEAD` is a 40-character hex SHA (matching `expected_base_commit` when supplied).
   - Verify `git status --porcelain` is empty (`is_clean_git=True`).
3. **AST Indexing (`_extract_code_structure`):**
   - Parse every `.py` file with `ast.parse()`.
   - Record module paths, top-level functions, `async def` functions, classes (bases, methods, docstrings), and formatted signatures (`_format_signature`).
   - Record `SyntaxError`s explicitly in `RepoMetadata.syntax_errors` and non-Python source files in `RepoMetadata.unsupported_files`.

## Limitations
- AST indexing captures syntactic structure, symbol locations, and signatures; it does **not** perform whole-program type inference or runtime call-graph resolution.
