# Setup: the ORG_STATS_TOKEN secret

The workflow `.github/workflows/stats.yml` refreshes the statistics in `profile/README.md` and the chart
`profile/activity.svg` once a day. Every other repository of the organization is private, so it needs a token
that can read them. Without it the workflow only prints a warning and changes nothing.

It only publishes aggregate numbers: commit counts, delivered branches, file counts, language shares and dates.
No commit messages, file names, branch names, people or e-mails.

## Step 1 · Create the token on GitHub (you create it, with your account)

1. Open: https://github.com/settings/personal-access-tokens/new
   (your account Settings → Developer settings → Personal access tokens → Fine-grained tokens → Generate new token)
2. Fill in:
   - Token name ......... ORG_STATS_TOKEN (Project-Usura/.github stats)
   - Resource owner ..... Project-Usura   (the organization, NOT your user)
   - Expiration ......... 1 year (or what you prefer; write down when it expires)
   - Repository access .. All repositories
   - Permissions → Repository permissions:
       Contents ......... Read-only
       Metadata ......... Read-only (selected automatically)
     Nothing else.
3. Generate token. Copy the value (it starts with github_pat_...).
   GitHub shows it only once. Do not paste it into any file or chat.

Note: if the organization requires approving tokens, it stays "pending" until you approve it at
https://github.com/organizations/Project-Usura/settings/personal-access-token-requests

## Step 2 · Add it as a secret of this repository

1. Open: https://github.com/Project-Usura/.github/settings/secrets/actions/new
   (repository .github → Settings → Secrets and variables → Actions → New repository secret)
2. Fill in:
   - Name ..... ORG_STATS_TOKEN    (exactly, in capitals)
   - Secret ... paste the token value
3. Add secret.

## Step 3 · Check

1. Open: https://github.com/Project-Usura/.github/actions/workflows/stats.yml
2. Run workflow → main.
3. The run must end green and push a commit "chore(stats): daily refresh". If it fails with "cannot read usura-…",
   the token has no access to that repository or is still pending approval.

## Running it by hand

```sh
GH_TOKEN=<token with read access> python scripts/stats.py
```

## Brand files

`brand/` holds the logo (`usura-mark.svg`, a slashed red U on ink), the organization avatar (500 × 500), the favicon (64 × 64) and the social
preview (1280 × 640). `brand/build.py` rebuilds them; it needs `fonttools`, `resvg-py` and the OFL fonts Metal Mania and
Chakra Petch. `brand/variants/` keeps the discarded variants.
