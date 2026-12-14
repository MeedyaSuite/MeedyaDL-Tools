# Security and code checking: setup guide

How automated dependency, code and secret checking works in this repository,
and the one-time steps in GitHub's Settings that a workflow file cannot do.

Last updated: 2026-12-14

## 1. What is already in the repository

| Feature | File | What it does | Covers |
| ------- | ---- | ------------ | ------ |
| Dependabot version updates | `.github/dependabot.yml` | Weekly, ONE grouped PR per branch (standing rule 13) bumping the GitHub Actions the workflows use; 7-day cooldown; minor/patch only | `alpha`, `beta`, `release-candidate`, `main` (one entry each) |
| Dependabot auto-merge | `.github/workflows/dependabot-auto-merge.yml` | Squash-merges a Dependabot PR once every check on it is green | PRs into the four branches |
| Security-fix forward-port | `.github/workflows/forward-port-security.yml` | Copies a Dependabot security fix merged to `main` onto `alpha`, `beta` and `release-candidate` (Dependabot security PRs can only target `main`), adding each fix to one rolling PR per branch | the three non-default branches |
| CodeQL code scanning | `.github/workflows/codeql.yml` | Scans the workflow files for injection, over-broad permissions and similar; weekly plus on every push and PR | the four branches |
| Dependency review | `.github/workflows/dependency-review.yml` | Fails a PR that introduces a known-vulnerable action | PRs into the four branches |
| Workflow lint | `.github/workflows/lint.yml` (already existed) | actionlint on every workflow change | every branch |
| Markdown lint | `.github/workflows/lint-markdown.yml` + `.markdownlint-cli2.jsonc` | markdownlint on every Markdown change (same check NetPLAYERapp and Go2My.Link-style repos use) | the four branches |
| Security policy | `SECURITY.md` | Tells people how to report a vulnerability privately | the whole repo |

Two things to know:

- **Dependabot reads its config only from `main`**, and scheduled and
  `workflow_run` workflows run from `main` too. Nothing above is fully live
  until `alpha` has been merged into `main`. The push and PR triggers of CodeQL
  and Dependency Review run from whichever branch you push to, so they start on
  `alpha` as soon as the files are there.
- **`beta` and `release-candidate` do not exist yet.** Their Dependabot entries
  log "target branch not found" and are skipped, and the forward-port workflow
  skips them with a notice. Everything starts working on its own once those
  branches are created. For CodeQL and Dependency Review to run on PRs into a
  new branch, the files must already be on that branch, so create it from
  `alpha` or `main` after the merge.

### What GitHub can not check for you

The 19 mirrored tools are binaries, not dependencies, so Dependabot alerts
cannot see them. They are covered like this instead:

- Daily **Populate Tools** run (06:00 UTC) compares upstream versions with
  `versions.json` and rebuilds anything that changed. An upstream security fix
  is therefore picked up within a day, with no action from you.
- **Pinned tools** (potrace, vtracer, ddrescue; cdrdao, cdparanoia and wodim
  once built) only change when someone edits `env:` in `populate.yml`. Check
  their upstream release notes or advisories monthly (see section 5).
- Major version bumps of GitHub Actions are ignored by Dependabot on purpose.
  Check for them by hand each quarter.

## 2. Settings only you can switch on (do these once)

> **About the GitHub Advanced Security trial (started December 2026):** this
> repository is public, so every feature below is free for it and does not
> depend on the trial. The trial matters for the private repositories. Starting
> it does not switch the features on for a repo: each toggle below still has to
> be turned on here (or a code security configuration applied to the repo from
> the organisation's **Settings > Code security**). On 2026-12-14 the repo's
> settings still reported secret scanning and push protection as disabled.

GitHub does not let an automated session change repository settings (the API
refused every settings write here), so these are manual. You need admin
rights on the repository. This repository is public, so every feature below is free. (NetPLAYERapp and
Go2My.Link are private, where CodeQL, secret scanning and dependency review
need paid Advanced Security; that is why those two run only Dependabot,
actionlint and language linters. Here we can use all of them.)

Open the repo, then **Settings** (top bar, far right).

### 2.1 Dependabot alerts, security updates and the dependency graph

1. Left sidebar: **Advanced Security** (older layout: **Code security and analysis**).
2. **Dependency graph**: click **Enable**. It was **off** on 2026-12-14 (the
   Dependency Review check got `Forbidden` and the SBOM API returned 404), even
   though the repo is public. Dependency review cannot pass until it is on.
3. **Dependabot alerts**: click **Enable**. GitHub then raises an alert when a
   dependency has a known vulnerability.
4. **Dependabot security updates**: click **Enable**. GitHub then opens a PR
   with the fix, against `main`. The forward-port workflow copies it to the
   other branches after it merges.
5. **Grouped security updates**: click **Enable** (puts several fixes in one PR).
6. **Dependabot version updates**: shows as configured once `dependabot.yml` is
   on `main`. Check **Insights > Dependency graph > Dependabot** after the
   merge to see each entry's last run and any error.

### 2.2 Secret scanning and push protection

Same page (**Advanced Security**):

1. **Secret scanning**: **Enable**.
2. **Push protection**: **Enable**. A push that contains a recognised token or
   key is blocked before it reaches GitHub.
3. Under **Secret scanning**, tick **Scan for non-provider patterns** and
   **Validity checks** if they are offered. They find generic secrets and tell
   you whether a leaked token is still live.

### 2.3 Private vulnerability reporting

1. Same page: **Private vulnerability reporting**: **Enable**.
2. This is what `SECURITY.md` points people at. Reports land under
   **Security > Advisories**, and only maintainers see them.

### 2.4 Code scanning (CodeQL)

Nothing to switch on: `codeql.yml` does it. Just check that
**Code scanning > CodeQL analysis > Default setup** says **Not configured**
(it is today). If someone turns Default setup on, every scan fails with a
conflict; turn it off again.

Optional but free: on the same page, enable **Copilot Autofix** (suggested
fixes on code-scanning alerts) if it is offered.

### 2.5 Let the workflows open and merge PRs

1. **Settings > Actions > General**.
2. **Workflow permissions**: leave **Read repository contents and packages
   permissions** selected.
3. Tick **Allow GitHub Actions to create and approve pull requests**, then
   **Save**. The forward-port workflow needs this to open its PRs. (If your
   organisation hides it, an owner must allow it at organisation level first:
   organisation **Settings > Actions > General**.)
4. Auto-merge uses the built-in token and needs no further setting.

### 2.6 Optional: a token so automatic merges trigger more automation

By default a merge done by a workflow does not start other workflows (a GitHub
safeguard). The setup still works without a token: auto-merge dispatches the
forward-port workflow itself. What you lose is that a merge into `main` does
not trigger the Populate Tools push build, and forward-port PRs get no
automatic CI.

To get both, add a secret named `RELEASE_PAT` (the same name MeedyaDL uses):

1. GitHub avatar > **Settings > Developer settings > Personal access tokens >
   Fine-grained tokens > Generate new token**.
2. **Resource owner**: MeedyaSuite. **Repository access**: Only select
   repositories > MeedyaDL-Tools.
3. **Repository permissions**: Contents **Read and write**, Pull requests
   **Read and write**, Metadata **Read-only**. Set an expiry (90 days or a
   year) and put the renewal date in your calendar.
4. **Generate token** and copy it.
5. In the repo: **Settings > Secrets and variables > Actions > New repository
   secret**. Name `RELEASE_PAT`, paste the token, **Add secret**.
6. Dependabot PRs read **Dependabot secrets**, a separate store, so also add
   it under **Secrets and variables > Dependabot** only if a Dependabot-run
   workflow ever needs it. The workflows here do not, so skip this.

Never paste the token into chat, an issue or a file in the repo.

### 2.7 Optional: make findings block a merge

Branch rulesets already exist (**Settings > Rules > Rulesets**: "Protect Main
branch" and "Protect core branches", both currently set to *Disabled*).
When you want enforcement:

1. Open a ruleset, set **Enforcement status** to **Active**, and make sure
   **Target branches** include `main`, `alpha`, `beta` and `release-candidate`.
2. Tick **Require status checks to pass** and add: `actionlint`,
   `Analyze (actions)`, `Dependency review`.
3. Tick **Require code scanning results** and choose CodeQL, with alert
   threshold **High or higher** for security alerts.
4. Do **not** add the Populate Tools jobs as required checks: several of them
   are `continue-on-error` and are skipped on most PRs.
5. If Dependabot PRs must still merge by themselves, leave **Require a pull
   request before merging** off, or leave approvals at 0 (the auto-merge
   workflow does not approve PRs).

Turn enforcement on only after the first CodeQL and Dependency Review runs
have passed, otherwise you will block your own PRs.

## 3. First-merge checklist

After `alpha` is merged into `main`:

1. **Actions** tab: confirm `CodeQL`, `Dependency Review` and `Lint Workflows`
   ran and are green on the merge.
2. **Security > Code scanning**: the first CodeQL results appear. Triage
   any alerts (see section 4).
3. **Insights > Dependency graph > Dependabot**: each of the four entries shows
   a run. `alpha` and `main` should be fine; `beta` and `release-candidate`
   report "branch not found" until they exist.
4. **Actions > Dependabot auto-merge**: after the first Dependabot PR, check
   the run log says it waited for the checks and merged.
5. Create `beta` and `release-candidate` when you are ready, from `alpha` or
   `main`, so the workflows come with them.

## 4. Day-to-day: what to do when something fires

| You see | Meaning | What to do |
| ------- | ------- | ---------- |
| A Dependabot PR | A newer action version | Nothing: it merges itself once checks are green. If a check is red, open the PR and read the failed job; close it or fix it |
| A Dependabot PR labelled `security` into `main` | A vulnerable action version | Same, but act promptly. After it merges, a forward-port PR appears for each other branch; merge those |
| An issue "Manual forward-port needed" | The cherry-pick conflicted | Apply the same change by hand on that branch |
| Security > Code scanning alert | CodeQL found a risky pattern in a workflow | Open it, read the explanation and the highlighted line, fix it or dismiss with a reason |
| Security > Secret scanning alert | A secret was committed | **Revoke the secret at its provider first**, then remove it from the repo. Rotating matters more than deleting |
| A failed Dependency Review check | The PR adds a vulnerable action | Use a patched version |

## 5. Monthly manual routine (10 minutes)

1. Security tab: clear or dismiss every open alert.
2. Read the release notes of the pinned tools (potrace, vtracer, ddrescue)
   for security fixes. To bump one, change its version in the `env:` block of
   `populate.yml` in a PR (pinned tools are bumped deliberately, never
   automatically).
3. **Actions > Populate Tools**: confirm the last daily run is green and that
   no tool is stuck on an old version in `versions.json`.
4. Check each action used in the workflows for a new **major** version on its
   releases page (Dependabot ignores majors on purpose).
5. Rotate `RELEASE_PAT` if it expires within a month.
