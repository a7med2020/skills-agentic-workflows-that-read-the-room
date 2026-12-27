---
name: update-github-info
description: Manual agentic demo for Mona's GitHub Info site; scheduled updates use the deterministic companion workflow.
on:
  workflow_dispatch:
model: gpt-5.6-sol
permissions:
  contents: read
engine:
  id: copilot
  env:
    COPILOT_GITHUB_TOKEN: ${{ secrets.COPILOT_GITHUB_TOKEN }}
network:
  allowed:
    - github
    - awesome-copilot.github.com
tools:
  edit:
  web-fetch:
safe-outputs:
  create-pull-request:
    draft: false
    allowed-files:
      - "site/content/github-info.md"
---

# Update GitHub Info (Agentic Demo)

This manually triggered Agentic Workflow is retained for the exercise. The daily
production update runs without AI inference through
`.github/workflows/update-github-info-deterministic.yml`.

1. Read `notes/mona-notes.md` and follow Mona's editorial guidance.
2. Fetch `https://github.blog/latest/` with web-fetch.
3. Fetch `https://github.blog/changelog/` with web-fetch.
4. Fetch `https://awesome-copilot.github.com/workflows/` with web-fetch.
5. Review the current `site/content/github-info.md`.
6. Update only `site/content/github-info.md` with concise, practical GitHub guidance based on the notes and the official sources.
7. Mention the source whenever a change comes from the GitHub Blog, GitHub Changelog, or Awesome Copilot.
8. Use the configured `create-pull-request` safe output to open a non-draft pull request for Mona to review.

Do not write directly to `main`, edit any other file, or create the pull request through a direct GitHub write. If the sources do not justify a meaningful update, call `noop` with a brief reason instead.
