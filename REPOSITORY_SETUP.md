# GitHub repository settings

Use these values when creating the GitHub repository.

- **Repository name:** `dryskill`
- **Description:** `Static security and quality analysis for AI-agent skills. Extracts action plans and flags risky instructions before installation.`
- **Suggested topics:** `ai-agent`, `agent-skills`, `security`, `static-analysis`, `python`, `cli`, `claude-code`, `codex`, `supply-chain-security`
- **License:** MIT
- **Default branch:** `main`
- **Visibility:** Choose public or private based on how you want to distribute the project.

## Create and push with GitHub CLI

After extracting this project and opening a terminal in its root directory, run:

```bash
gh auth login
gh repo create Vvixek-Personal/dryskill \
  --source . \
  --remote origin \
  --push \
  --description "Static security and quality analysis for AI-agent skills. Extracts action plans and flags risky instructions before installation."
```

GitHub CLI will guide you through repository visibility if it is not supplied as a flag. The command creates the remote repository, adds it as `origin`, and pushes the current project.
