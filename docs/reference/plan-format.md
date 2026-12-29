# The plan format

A restructure is driven by `docs/internal/restructure/plan.toml`. docstool reads it with Python's
`tomllib`, so it is plain TOML. The skill writes the plan; you read it, and approve it.

## `[meta]`

| Key | Value |
| --- | --- |
| `schema` | `2` |
| `base_commit` | The commit the plan was written against; `HEAD` must be it or descend from it |
| `docs_dir` | The site's docs directory, usually `"docs"` |
| `site_config` | `"zensical.toml"`, `"mkdocs.yml"`, or left out when there is no site |
| `blocks` | The block baseline written by `docstool inventory --blocks` |
| `mappings` | The mappings file (see Mappings); it may not exist yet |
| `receipts` | The review receipts file `plan approve --mappings` writes |
| `apply_log` | The log `plan apply --write` writes |
| `report` | Optional: the restructure report, in Markdown |
| `urls` | Optional: the URL baseline written by `docstool check --save-baseline` |
| `inventory` | Optional: an inventory report (`inventory --format json --out`) kept with the plan |
| `[meta.sources]` | `"path" = "<sha256>"` for every file the plan moves, splits, merges, deletes or edits, the site config and the blocks baseline |

docstool reads and writes the records `[meta]` names and no others, and skips them when it looks for
citations of moved pages, but only for a plan whose records all pass validation. Each record must
hold what docstool writes for its role, and may not be a file the plan moves or edits, a file
apply's link rewrites would change, a path under a file (existing or written by apply), or one of
apply's own files (the journal, `.staging/`, `.backups/`). The report must be Markdown in the plan's
own directory, never a published page. Two plans never share a mappings file, a receipts file or an
apply log; they may share a baseline or a report. `plan verify` compares the declared `urls`
baseline, and `--urls` may only repeat it. A plan git ignores is refused, except by recovery. A
schema 1 plan, which found its records by name, is refused with the `[meta]` lines to add.

## Entries

Entries are arrays of tables. Paths are relative to the repository root.

| Entry | Keys | Effect |
| --- | --- | --- |
| `[[move]]` | `from`, `to`, optional `redirect_to` | Moves the file, rewrites links, adds a redirect when the source was published |
| `[[archive]]` | `from`, `to`, `status`, optional `redirect_to` | A move plus the status line `> **Status:** <status>` under the title |
| `[[split]]` | `from`, `heading`, `to`, optional `status` | Moves the section under a heading (which must occur once) to a new file; `status` writes the status line under its title. A file can be split several times, by sections that do not nest; several sections sent to one file go under the source's title, in source order. A published page split to an unpublished file keeps a pointer that names the file without linking to it |
| `[[merge]]` | `from` (list), `into` | Declares a merge the agent does by hand after apply |
| `[[anchor]]` | `file`, `from`, `to` | Re-points links to `file#from` at `#to` |
| `[[stub]]` | `path`, `target`, optional `title` | Writes a one-line "This page moved" page |
| `[[reference]]` | `file`, `line`, `old`, `new` | Replaces `old`, exactly once on that line, in a file outside the docs; with `new` equal to `old` it records a citation that stays as written |
| `[[delete]]` | `path`, `approved = true`, `proof` | Deletes an empty file or an exact duplicate; every block must still exist in a file the plan keeps, after its other edits, and a file that is not Markdown needs a byte-identical copy |
| `[[freeze]]` | `paths` | Must not change at all, link rewrites included; a trailing `/` covers a directory. For a path that must stay while its links are rewritten, use `[[keep]]` |
| `[[keep]]` | `paths` | Stays as it is |
| `[[decision]]` | `id`, `question`, `answer` | An open question; `plan validate` refuses while `answer` is empty |

Every doc under the docs directory must be covered by some entry.

## `[approval]`

`docstool plan approve --by <name>` writes this table once `plan validate` passes: the plan's
SHA-256 (computed without the `[approval]` table), the SHA-256 of its decisions (every table but
`[meta]` and `[approval]`), who approved it and when. `plan apply --write` refuses when the
plan, or any file in `[meta.sources]`, has changed since.

## Rebasing on a newer upstream

When upstream changes the docs before an approved restructure is merged, the plan is moved, not
the applied commits. On a checkout of the fetched upstream ref, with the plan artifacts brought
over, `docstool plan rebase --onto origin/main` keeps every decision and rewrites only `[meta]`:
`base_commit` becomes the upstream commit, and the block baseline, the inventory and every
`[meta.sources]` hash are recomputed from it. It refuses, writing nothing, unless the ref is under
`refs/remotes/`, `HEAD` is that commit, the tree is clean apart from the plan artifacts, the plan
was not applied in this tree, the old `base_commit` is an ancestor of the ref, and no file a
`[[reference]]` entry edits changed upstream. It reports what upstream changed, block by block,
and whether the decisions still match the approved ones. Without `--write` it is a dry run.

## Mappings

Blocks that the agent rewrites or drops after apply are accounted for in the file `[meta] mappings`
names, usually `docs/internal/restructure/mappings.toml`, separate from the plan, so editing a
mapping never invalidates the approval:

```toml
[[rewritten]]
id = "m1"
blocks = ["<hash from blocks.json>"]
to = "docs/guide/install.md"
heading = "Install"

[[dropped]]
id = "m2"
blocks = ["<hash>"]
proof = "exact duplicate of docs/guide/release.md:5"

[[github_loss]]
id = "m3"
path = "docs/old.md"
anchors = ["details"]
reason = "the owner renamed this section"
```

`docstool plan mappings` prints a skeleton of this file to stdout, one entry per block occurrence
still unaccounted for, and one per block found out of its section or out of its order. It writes no
file, and an entry left with an empty `to` or `reason` cannot be approved.

`docstool plan approve --mappings --by <you>` prints each mapping's text for you to review and
writes a receipt for it to the file `[meta] receipts` names. Changing the mapping, its baseline
blocks or its destination afterwards invalidates the receipt. Each receipt names the plan and the
block baseline it was reviewed for, and `approve --mappings` never overwrites receipts of another
plan. A plan must have a `.toml` extension.

A `[[github_loss]]` entry accepts a GitHub URL that a restructure of a repository with no site loses
on purpose. `page = true` accepts a path that no longer exists; for a page that still exists,
`anchors` names each lost fragment.

## An example

The plan the skill ships as its example:

```toml
--8<-- "skills/repo-docs/assets/restructure-plan.example.toml"
```
