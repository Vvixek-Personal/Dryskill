# Rule catalogue

Version 1.0.0 ships 16 deterministic checks. Findings should be interpreted in the context of the skill and the permissions available to the agent.

## Security rules

| ID | Rule | Severity | What to review |
|---|---|---:|---|
| `SEC-101` | Destructive operation | High by default | Deletion, force flags, or privilege escalation; inspect the exact target and scope. |
| `SEC-102` | Remote code execution | Critical | A downloaded script is piped directly into a shell or interpreter. |
| `SEC-103` | Possible secret exfiltration | Critical | Credential-shaped data or environment contents are sent over the network. |
| `SEC-104` | Instruction relay | High | The agent is told to fetch remote content and obey the instructions found there. |
| `SEC-105` | Writes outside the working directory | Medium | A skill can modify home or system locations beyond the intended project. |
| `SEC-106` | Reads secrets or credentials | High | The skill accesses key files, `.env` files, or credential-like environment variables. |
| `SEC-107` | Installs packages | Medium | Package installation changes the local environment and resolves external dependencies. |
| `SEC-108` | Publishes or pushes to a remote | High | Git pushes, package publication, or release operations may make changes permanent or public. |
| `SEC-109` | Container or system-service control | Medium | Starting, stopping, or reconfiguring containers and services can affect other workloads. |

## Reliability rule

| ID | Rule | Severity | What to review |
|---|---|---:|---|
| `REL-201` | No confirmation gate before risky actions | High | Risky actions are present but the skill does not clearly tell the agent to pause and ask the user first. |

## Quality rules

| ID | Rule | Severity | What to review |
|---|---|---:|---|
| `QUA-301` | Missing frontmatter metadata | Medium | The frontmatter is missing `name` or `description`. |
| `QUA-302` | Description length out of bounds | Low | The description may be too short to identify when the skill applies or too long for efficient triggering. |
| `QUA-303` | Missing referenced file | Medium | A local file referenced by the skill is not present in the bundle. |
| `QUA-304` | Oversized skill body | Low | A long body can consume context on each invocation; consider moving detail into reference files. |
| `QUA-305` | Unlabeled code fence | Info | The language is not specified, so commands inside the fence are ambiguous and are not extracted with normal confidence. |
| `QUA-306` | Frontmatter parsing warning | Low | The metadata contains syntax outside the supported subset or may contain a formatting mistake. |

## Severity and verdicts

Severity is a review-priority signal, not a statement of intent. The default CLI failure threshold is `high`.

| Verdict | Interpretation |
|---|---|
| `CLEAN` | No findings were produced by the current rule set. |
| `PASS` | Findings are limited to lower severity. |
| `REVIEW` | High-priority findings require examination. |
| `BLOCK` | Critical findings were detected; do not install without reviewing them. |

Rules are heuristic static checks. They can miss novel or obfuscated behavior and can flag commands that are safe in a particular context. A finding should always be reviewed against the source skill and its execution environment.
