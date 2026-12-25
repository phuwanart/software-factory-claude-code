# Architecture

Read it when you add a route, a table, a controller or a concern. How each feature area works is in `design/` (index in `design/README.md`).

- **Routes**: <fill: how routes are declared; the root; nesting>
- **Controllers**: <fill: response formats each write action answers; the status for a failed save and for a redirect after a write; strong params style>
- **Turbo Stream targets**: <fill: where target ids come from>
- **Tables**: changed only through migrations, committed with the `db/schema.rb` they produce. <fill: Authentication and how queries are scoped to the signed-in user, or "No auth exists yet">
