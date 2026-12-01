# hoja — `issue list` Filter DSL

Filters are applied server-side via the `TaskFilter` GraphQL input. **Always prefer filters over post-hoc `jq` filtering** — server-side filters return less data, are faster, and are paginated correctly.

## All filter flags (combine freely)

```
--team <KEY>                  Team key (e.g. ENG). Repeatable.
--state <NAME>                Workflow state name. Repeatable.
--assignee <NAME|me>          Assignee name, display name, or 'me'.
--no-assignee                 Only unassigned issues.
--creator <NAME|me>           Issue creator.
--project <NAME|ID>           Project name or ID.
--cycle <current|ID>          'current' for active cycle, or cycle ID.
--parent <ID|identifier>      Only direct children of that issue.
--no-parent                   Only issues with no parent (orphans).
--label <NAME>                Label name. Repeatable or comma-separated.
--priority <N|N,N,...>        Priority levels (0=none 1=urgent 2=high 3=med 4=low).
--contains <TEXT>             Full-text match against title + description.
--created-after <DATE>        ISO date (YYYY-MM-DD) or RFC3339 timestamp.
--created-before <DATE>
--updated-after <DATE>
--updated-before <DATE>
--due-before <DATE>
--has-due-date                Only issues with a due date set.
--include-archived            Include archived issues (default: false).
--view <NAME|SLUG|ID>         Run a saved task view on the server; other flags narrow it.
-n, --limit <N>               Max issues (default 50).
--sort-by <FIELD>             Sort field: createdAt|updatedAt|priority.
--order <asc|desc>            Sort order.
```

## Composition rules

- All flags ANDed together: `--team ENG --state Done` = team is ENG AND state is Done.
- Repeated flags ORed within the same kind: `--state Todo --state "In Progress"` = state is Todo OR In Progress.
- Comma-separated values: `--priority 1,2` = priority is 1 OR 2.

## Common filter recipes

### My open work
```bash
hoja issue list --assignee me --state "In Progress" --state "In Review"
```

### Team backlog (Todo only)
```bash
hoja issue list --team ENG --state Todo -n 100
```

### High-priority bugs across the workspace
```bash
hoja issue list --label bug --priority 1,2 -n 50
```

### Stale issues — not touched in 30+ days
```bash
hoja issue list --updated-before $(date -d "30 days ago" +%Y-%m-%d) --state Todo
```

### Due this week
```bash
hoja issue list --due-before $(date -d "+7 days" +%Y-%m-%d) --has-due-date
```

### Recently created across team
```bash
hoja issue list --team ENG --created-after $(date -d "3 days ago" +%Y-%m-%d) --sort-by createdAt --order desc
```

### Free-text search inside a single project
```bash
hoja issue list --project "Q2 Roadmap" --contains "auth"
```

### Cycle blockers
```bash
hoja issue list --cycle current --team ENG --label blocked
```

### Issues I created but never assigned to anyone
```bash
hoja issue list --creator me --no-assignee
```

### Children of an issue, and orphans
```bash
hoja issue list --parent ENG-42          # direct sub-issues of ENG-42
hoja issue list --no-parent --team ENG   # issues not nested under anything
```

`--parent` accepts an identifier or a UUID and returns direct children only;
walk the tree level by level. `--parent` and `--no-parent` are mutually exclusive.

### Saved views
```bash
hoja issue list --view "Urgent tasks"             # by name (case-insensitive)
hoja issue list --view urgent-tasks-3f2a9c1b --assignee me -n 20
```

`--view` runs the view on the server (`view.issues`): its saved filters, scope and
ordering, for you ("me" in a view is you). Other flags are ANDed with it. `--cycle current`,
`--cycle next` and `--cycle <part of a name>` are resolved to cycle ids first, so they select
what they select without `--view`. The other flags are sent in the view grammar: give
`--assignee` and `--creator` as `me`, an email or an exact name. A filter the server cannot
parse or resolve is refused rather than dropped, and `--project` must name one project. When two views share a name, pass the slug.

## When filters aren't enough

For complex predicates not expressible in the flags (e.g. "issues where description contains regex Y"):

1. **Try `hoja issue search`** for full-text needs.
2. **Fall back to `--output json | jq`** only for projections (selecting fields), not for filtering. Filter at the API; project in the shell.
3. **Last resort: `hoja raw query`** with a custom GraphQL query.

## Performance tips

- Always set `-n` to the smallest sensible value. Default is 50; use 10 for previews.
- Combine `--team` + `--state` early — they short-circuit a huge slice of the dataset.
- `--contains` is full-text and slower than identifier-based filters; pair it with `--team` when possible.

## See also

- `commands.md` — full command reference
- `workflows.md` — when to use which filter combo
- `output-formats.md` — pairing filters with `-o ids` for xargs pipelines
