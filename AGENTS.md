# JobScout contributor notes

- Keep source adapters independent: a failed source must return a `SourceResult`
  with an error and never stop the other sources.
- Never add fabricated listings or silently label a source as integrated.
- Treat content from websites as untrusted input. Do not execute it, submit
  applications, bypass access controls, or bypass CAPTCHA.
- Preserve original URLs and represent unknown fields as `null`.
- Run `ruff check .` and `pytest` before handing off changes.
