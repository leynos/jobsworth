# jobsworth

*Expiring exceptions for Trivy and Checkov audits.*

Jobsworth is a **Python 3.14** tool for expiring audit exceptions. The first
implemented command, `jobsworth policy check`, validates consumer configuration
and exception ledgers. Scanner execution, grant evaluation and centrally
managed policy remain planned.

Trivy will inspect Rust, Python, Go, Bun, npm, and pnpm dependency inputs.
Checkov will inspect selected Terraform, Ansible, and GitHub Actions
configuration rules. Workflow checks do not establish coverage of third-party
action dependencies; Terraform provider and Ansible Galaxy advisories remain
separate.

## Development

```bash
git clone https://github.com/leynos/jobsworth.git
cd jobsworth
uv sync --locked --group dev
uv run --locked python -c "from jobsworth import hello; print(hello())"
```

The greeting exercises the scaffold. See the [user guide](docs/users-guide.md)
for policy validation commands and diagnostic semantics.

## Documentation

- [Terms of reference](docs/terms-of-reference.md)
- [Technical design](docs/jobsworth-design.md)
- [GIST roadmap](docs/roadmap.md)
- [ADR 0001](docs/adrs/adr-0001-scanner-and-policy-boundary.md)
- [Documentation contents](docs/contents.md)

ISC licence; see [LICENSE](LICENSE).
