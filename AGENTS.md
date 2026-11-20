# Agent instructions

Read [START_HERE.md](START_HERE.md) before you change anything. It has the setup steps and the rules for this repository.

If `content.yaml` still names Jordan Sample, setup is not finished. Begin at step 1 of START_HERE.md.

Checks to run after any change:

```sh
uv run python -m unittest discover -s tests
uv run python build.py --profile all --theme all
```
