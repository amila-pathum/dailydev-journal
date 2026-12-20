# DailyDev Journal

An automated developer inspiration journal.

## Features

- Occasional quotes using ZenQuotes API
- Python automation
- JSON data storage
- GitHub Actions CI/CD
- GitHub Pages hosting

## Technologies

- Python
- HTML, CSS, JavaScript
- GitHub Actions
- GitHub Pages
- ZenQuotes API

## Automation

The GitHub Actions workflow checks every day at **23:45 Sri Lanka time**.

- After each journal update, it randomly leaves **1, 2, or 3 full days** without
  journal commits (updates are at least 2–4 calendar days apart).
- The next eligible date is stored as `next_update` with the quote. Rerunning
  the workflow does not change that date. Older entries default to a one-day break.
- On an eligible day, it checks the user's GitHub commit contributions since
  Sri Lanka midnight. If any exist, it skips the update and checks tomorrow.
- Otherwise, it fetches a quote, updates JSON data, commits and deploys the site.
  Skipped runs still deploy the existing site, but create no commit or state change.
- Manual runs follow the same rules. Activity-check failures stop the run without
  adding a quote. Random gaps can repeat; they do not follow a fixed rotation.

### Configuration

Keep repository variables `GIT_USER_NAME` and `GIT_USER_EMAIL` configured for
commit attribution. The email should be associated with your GitHub account.
The activity check defaults to the repository owner; set repository variable
`GH_USERNAME` to check a different personal GitHub username.

By default, the check uses the workflow's `GITHUB_TOKEN`. For private/internal
contributions, add a repository secret `ACTIVITY_TOKEN` with a personal token
authorized to read those contributions (`read:user` for a classic token).
See [GitHub's contribution API documentation](https://docs.github.com/en/graphql/reference/objects#contributionscollection).

This checks GitHub's contribution graph data, not every commit on every branch.
Visibility and indexing delays can affect the result, and commits made after
the check cannot be detected. Scheduled runs may also be delayed by GitHub.

Run locally with `GH_TOKEN` and `GH_USERNAME` set: `python update.py`.
