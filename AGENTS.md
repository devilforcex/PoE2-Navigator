# PoE2 Navigator

- Use subagents when independent checks or parallel tasks are useful. Keep ownership of edits separate and verify each result before recording completion.

- Read the applicable Vault rules and any dedicated project memory before working. Then read PROJECT_MEMORY.md, README.md and ROADMAP.md. Keep a versioned evidence trail here. Do not mix project memories.
- Replies to Stan in Bulgarian. Source, documentation and commit messages in English.
- Use the dedicated D: working tree. Never install to the system Python, C:, AppData or another project. Use the existing x64 CPython 3.13 to bootstrap only the project virtual environment. Do not relocate a virtual environment.
- Branch policy for every model, agent and component: main is the only long-lived branch. Use at most one temporary working branch per repository for tests and a PR; merge verified changes to main, then retire only the merged branch. Never force-push or discard unmerged work. Review changes and check CI. Never publish personal paths, log lines, frames, databases, secrets or account data.
- Before changing integrations, check https://www.pathofexile.com/developer/docs and the Terms of Use. No input generation, continuous screen reads, clipboard monitoring, game memory access, injection, network inspection, asset extraction or modifications to the game. Keep F6 manual, one frame maximum, local and ephemeral. Limit log access to opt-in read-only zone events.
- Preserve reversible progress changes. Do not infer completion from entering an area. Validate both languages and absent targets. Record tests actually run and any unverified claims.

- Maintain ROADMAP.md as the living task register. Add new work with stable IDs, update Current, Planned, Failed, Blocked and Done after each task, preserve failure history and keep the resume paragraph synchronized with verified evidence.
