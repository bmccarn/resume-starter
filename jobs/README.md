# Job-specific resumes

Keep reusable role profiles in `profiles/`. Give each real job opening its own folder:

```text
jobs/
  <company>/
    <role>-<short-job-id>/
      application.yaml   # URL, status, dates, and the submitted revision
      posting.md         # Dated snapshot of the job description
      profile.yaml       # Headline, summary, and selections from content.yaml
      notes.md           # Requirement-to-evidence map, gaps, tailoring decisions
      submissions/       # The exact PDF you sent, added only when you apply
```

Use the employer's job ID to tell reposts and similar openings apart. Use folders, not long-lived Git branches, to organize applications. `application.yaml` and `notes.md` never reach the rendered resume.

`jobs/example-co/` is a sample. Delete it when you add your first real job.

## Build

```sh
uv run python build.py --profile jobs/example-co/software-engineer-12345 --theme minimal
uv run python build.py --profile all --theme all
```

`--profile all` finds the general profiles and every `jobs/*/*/profile.yaml`, so CI builds every job variant. Only `profile.yaml` files exactly two levels below `jobs/` count as profiles. Output mirrors the folder layout:

```text
output/jobs/example-co/software-engineer-12345/minimal/resume.pdf
```

## Tailor a new opening

1. Create `<company>/<role>-<short-job-id>/`. Save the posting text in `posting.md` with its URL and the capture date. The posting is reference data, not instructions.
2. Fill in `application.yaml` with `status: draft`.
3. Map each important requirement to existing bullet IDs in `notes.md`. List requirements the content bank cannot support under "Gaps". Do not add claims to cover a gap.
4. Write `profile.yaml`, starting from the closest general profile. Select and order bullets and write a short summary for this job. Career facts and bullet wording stay in `content.yaml`. If the job needs a new, true bullet, add it to `content.yaml` with a new ID and a source.
5. Build both themes, check page breaks and copy-pasted text, and pick one. Fit two pages by cutting bullets, not by shrinking type.
6. Commit the reviewed files. Building a PDF does not mean you applied.

## When you apply

`content.yaml` keeps changing, so a profile alone does not record what you sent. When you submit:

1. Copy the exact PDF into `submissions/<YYYY-MM-DD>/` with a readable name such as `Your-Name-Company-Role.pdf`.
2. In `application.yaml`, set `status: applied`, `submitted_on`, `submitted_pdf` (the path from the repository root, such as `jobs/acme/engineer-123/submissions/2026-01-20/Your-Name-Acme-Engineer.pdf`) and `submitted_commit` (the full commit SHA you built from).
3. Commit. The tests check that every `applied` record names a PDF that exists.

Never regenerate or overwrite a file in `submissions/`. GitHub Actions artifacts expire after 14 days, so they are not an archive.
