# Resume as code

A Git repository for your resume. One YAML file holds your career facts. Short profile files select from it to produce a general resume, role-specific resumes, and a tailored resume for each job you apply to. [RenderCV](https://github.com/rendercv/rendercv) turns each one into a PDF.

The content here is sample data for a fictional person.

## Get your own copy

1. Click **Use this template** on GitHub, then **Create a new repository**.
2. Set the new repository to **Private**. It will hold your contact details and job search history.
3. Clone your new repository.

Do not fork this repository. A fork of a public repository is public.

To make the content yours, open your clone in an AI coding agent and say:

> Read START_HERE.md and help me set this up.

The agent will ask for your existing resumes, interview you to fill gaps, and replace the sample content.

## Build by hand

Install [uv](https://docs.astral.sh/uv/), then:

```sh
uv sync --locked
uv run python build.py                                   # default profile, both themes
uv run python build.py --profile master --theme minimal  # one profile, one theme
uv run python build.py --profile all --theme all         # everything
uv run python -m unittest discover -s tests              # checks
```

PDFs and PNG previews appear in `output/<profile>/<theme>/`. Git ignores that folder.

## Layout

| Path | Purpose |
| --- | --- |
| `content.yaml` | Every career fact, with stable IDs and source references |
| `profiles/` | General resumes that select and order content by ID |
| `jobs/` | One folder per job opening; see [jobs/README.md](jobs/README.md) |
| `themes/` | Page layout only |
| `docs/` | Source list and writing guide |

## License

MIT. See [LICENSE](LICENSE).
