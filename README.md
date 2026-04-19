# Personal LLM knowledge wiki

A vault for **research notes** where **Cursor (and other LLMs) maintain the wiki**: you collect sources, the agent compiles them into linked markdown, and you read everything in **Obsidian**. You rarely hand-edit the compiled wiki.

## Layout

| Path | Purpose |
|------|---------|
| `raw/` | Source material: clipped articles, papers, repos, datasets, images. Not the canonical narrative—summarize and link from the wiki. |
| (wiki root or `wiki/`) | Canonical `.md` articles, concepts, indices, backlinks. Keep a top-level **index** (e.g. `index.md`) updated. |
| `outputs/` (optional) | Session artifacts: long answers, Marp decks, plots, scratch—merge into the wiki when stable. |
| `figures/` or `assets/` (optional) | Generated or referenced images with stable paths for Obsidian. |
| `.cursor/rules/` | Cursor project rules so agents follow this workflow. |

Create folders as you need them; names can match your Obsidian vault.

## Workflow

1. **Ingest** — Drop or clip material into `raw/` (e.g. Obsidian Web Clipper, local PDFs, downloaded images).
2. **Compile** — Ask the LLM to summarize sources, add concept pages, backlinks, and update the index.
3. **Ask** — Complex Q&A over the corpus; at moderate size, good indices plus search often work well without a full RAG stack.
4. **Output** — Prefer new or updated `.md` (and Marp slides or plots when useful) so results live in the vault and compound.
5. **Health** — Occasional passes: broken links, orphans, stale summaries vs `raw/`, new cross-link ideas.

## Using Cursor

- Open **this folder** as the project root (same root Obsidian uses if possible).
- Use **@folder** on `raw/` and the wiki when grounding answers.
- See `.cursor/rules/llm-knowledge-wiki.mdc` for full agent conventions.

## Optional tooling

- **Search**: ripgrep/fd in terminal; optional small custom search CLI for the agent.
- **Links**: lychee or markdown-link-check.
- **Export**: Pandoc; **diagrams**: Mermaid CLI.
- **Obsidian**: Dataview, Marp; plugins for slides or graph views as you like.

## License

Personal use; add a license if you publish the vault.
