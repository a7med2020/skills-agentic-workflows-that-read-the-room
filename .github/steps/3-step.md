## Step 3: Run Mona's deterministic updater and review its pull request

The Agentic Workflow created in Step 2 remains available as a manual demo. Daily
website updates use a deterministic GitHub Actions workflow instead, so they do
not require model access, Copilot quota, or the `COPILOT_GITHUB_TOKEN` secret.

The updater reads the GitHub Blog and Changelog RSS feeds and the Awesome
Copilot workflows listing, writes source-attributed Markdown, runs offline unit
tests, and opens or updates a pull request. If a source cannot be read or its
response is malformed, the job fails without creating a partial update.

### :keyboard: Activity: Run and review the deterministic update

1. In GitHub, open **Actions** and select **Update GitHub Info (deterministic)**.
2. Select **Run workflow** and wait for the job to complete.
3. Open the pull request it creates or updates. Check that the changes are
   limited to `site/content/github-info.md` and that each entry links to its
   source.
4. Leave the pull request open for Mona to review, then refresh the exercise
   issue for the final review.

The workflow also runs daily. A scheduled run with no source changes does not
open a pull request.

<details>
<summary>Having trouble? 🤷</summary><br/>

- If the workflow fails, inspect the Actions log; a missing or invalid source
  response is reported as an error rather than silently ignored.
- If no pull request appears, check whether the page content changed. The PR
  action creates or updates a PR only when the generated page differs.
- The repository setting **Allow GitHub Actions to create and approve pull
  requests** must be enabled for `GITHUB_TOKEN` to create the review PR.

</details>
