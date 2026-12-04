# Increment 004 — dispatch and retrieval
The existing six-hour estate engine remains unchanged. The hourly modular index is the canonical public default-branch lookup. START.json uses the existing schema v1 fields repository, commit, tree, files[].blob and files[].raw_url; raw_url is immutable and commit-pinned. No alias or second database is necessary. The root agents/index.html and START.html are generated static views of the same index. The raw index is authoritative for latest committed data; branch-source Pages may lag bot pushes.
## Event receiver
The modular agent workflow accepts repository_dispatch type kuiper-agent-refresh. It recomputes public source identities, ignoring untrusted payload data. A cross-repository sender must use a narrowly scoped GitHub App token or fine-grained PAT with Contents write on kuiper-belt. The source repository GITHUB_TOKEN alone is not authorised for this. Store the credential as KUIPER_DISPATCH_TOKEN in the sending repository and explicitly approve before enabling the example. Never place the credential in code, payloads or public files. Hourly schedule and manual workflow_dispatch remain fallbacks.
Example manual command from an authorised gh session:
```sh
gh api repos/Ventusltd/kuiper-belt/dispatches -f event_type=kuiper-agent-refresh
```
The receiver is not proof that any sender has been configured. Default-branch identities are not PR candidate or deployment acceptance.
