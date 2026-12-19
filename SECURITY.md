# Security Policy

CronLens parses untrusted text (cron expressions and crontab files) and
never executes jobs, never touches the network and never evaluates input:
expressions are parsed with explicit grammar code only (no `eval`, no
shell). The next-run search is deadline-bounded so a hostile expression
cannot cause an unbounded loop.

Report vulnerabilities privately to the repository owner via GitHub
(Security → Report a vulnerability) instead of opening a public issue.
Supported version: the latest 1.x release.
