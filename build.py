"""Build role-specific resumes without duplicating career content."""
import argparse
import copy
from pathlib import Path
import re
import subprocess
import yaml

ROOT = Path(__file__).resolve().parent


def compose(source, profile, profile_name="profile"):
    """Select content by stable IDs, retaining facts only in the shared source."""
    unknown = set(profile) - {"sections", "entries", "highlights", "headline", "summary"}
    if unknown:
        raise ValueError(f"Unknown keys in {profile_name}: {sorted(unknown)}")
    document = copy.deepcopy(source)
    cv = document["cv"]
    sections = cv["sections"]
    selected = profile.get("sections", list(sections))
    unknown = set(selected) - set(sections)
    if unknown:
        raise ValueError(f"Unknown sections in {profile_name}: {sorted(unknown)}")
    if len(selected) != len(set(selected)):
        raise ValueError(f"Duplicate sections in {profile_name}")
    entry_selections = profile.get("entries", {})
    unused = set(entry_selections) - set(selected)
    if unused:
        raise ValueError(f"Entry selections for unselected sections: {sorted(unused)}")
    seen_ids = set()
    for entries in sections.values():
        for entry in entries:
            if isinstance(entry, dict) and "_id" in entry:
                entry_id = entry["_id"]
                if entry_id in seen_ids:
                    raise ValueError(f"Duplicate content ID: {entry_id}")
                seen_ids.add(entry_id)
    for section, entry_ids in entry_selections.items():
        available = {
            entry["_id"]: entry
            for entry in sections[section]
            if isinstance(entry, dict) and "_id" in entry
        }
        unknown = set(entry_ids) - set(available)
        if unknown:
            raise ValueError(f"Unknown entries in {section}: {sorted(unknown)}")
        if len(entry_ids) != len(set(entry_ids)):
            raise ValueError(f"Duplicate entry selections in {section}")
        if not entry_ids:
            raise ValueError(f"Empty entry selection for {section}; omit the section instead")
        sections[section] = [available[entry_id] for entry_id in entry_ids]
    cv["sections"] = {key: sections[key] for key in selected}
    if "headline" in profile:
        cv["headline"] = profile["headline"]
    if "summary" in profile:
        if "summary" not in selected:
            raise ValueError("A summary override requires selecting the summary section")
        cv["sections"]["summary"] = [profile["summary"]]
    highlight_selections = profile.get("highlights", {})
    selected_entries = {
        entry["_id"]: entry
        for entries in cv["sections"].values()
        for entry in entries
        if isinstance(entry, dict) and "_id" in entry
    }
    unknown = set(highlight_selections) - set(selected_entries)
    if unknown:
        raise ValueError(f"Highlight selections for unselected entries: {sorted(unknown)}")
    # Validate the whole content bank, even bullets hidden by the selected profile.
    bullet_ids = set()
    for entries in source["cv"]["sections"].values():
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            for bullet in entry.get("highlights", []):
                if isinstance(bullet, str):
                    continue  # Existing RenderCV string bullets remain supported.
                if (not isinstance(bullet, dict) or set(bullet) != {"_id", "text"}
                        or not isinstance(bullet["_id"], str) or not bullet["_id"]
                        or not isinstance(bullet["text"], str) or not bullet["text"].strip()):
                    raise ValueError("Structured highlights require nonempty _id and text")
                if bullet["_id"] in bullet_ids or bullet["_id"] in seen_ids:
                    raise ValueError(f"Duplicate highlight ID: {bullet['_id']}")
                bullet_ids.add(bullet["_id"])
    for entry_id, entry in selected_entries.items():
        bullets = entry.get("highlights", [])
        if entry_id in highlight_selections:
            ids = highlight_selections[entry_id]
            available = {b["_id"]: b for b in bullets if isinstance(b, dict)}
            if not ids or len(ids) != len(set(ids)):
                raise ValueError(f"Empty or duplicate highlight selection: {entry_id}")
            unknown = set(ids) - set(available)
            if unknown:
                raise ValueError(f"Unknown highlights for {entry_id}: {sorted(unknown)}")
            bullets = [available[bid] for bid in ids]
        if "highlights" in entry:
            entry["highlights"] = [b["text"] if isinstance(b, dict) else b for b in bullets]
    for entries in cv["sections"].values():
        for entry in entries:
            if isinstance(entry, dict):
                for key in [k for k in entry if k.startswith("_")]:
                    entry.pop(key)  # Editorial metadata (_id, _sources, _client) never renders.
    return document


def discover_profiles(root=ROOT):
    """General profiles plus job-local profiles, keyed by stable relative names."""
    profiles = {p.stem: p for p in sorted((root / "profiles").glob("*.yaml"))}
    for path in sorted((root / "jobs").glob("*/*/profile.yaml")):
        profiles[path.parent.relative_to(root).as_posix()] = path
    return profiles


def page_count(pdf):
    # shortcut: Typst writes one uncompressed /Type /Page object per page; use a PDF library if RenderCV compresses object streams.
    return len(re.findall(rb"/Type\s*/Page(?!s)", pdf.read_bytes()))


def build(profile_name, theme_name):
    source = yaml.safe_load((ROOT / "content.yaml").read_text())
    profile = yaml.safe_load(discover_profiles()[profile_name].read_text())
    document = compose(source, profile, profile_name)
    destination = ROOT / "output" / profile_name / theme_name
    destination.mkdir(parents=True, exist_ok=True)
    input_path = destination / "input.yaml"
    input_path.write_text(yaml.safe_dump(document, sort_keys=False, allow_unicode=True))
    subprocess.run([
        "rendercv", "render", str(input_path),
        "--design", str(ROOT / "themes" / f"{theme_name}.yaml"),
        "--pdf-path", str(destination / "resume.pdf"),
        "--png-path", str(destination / "preview.png"),
        "--dont-generate-html", "--dont-generate-markdown",
    ], cwd=destination, check=True)
    pdf = destination / "resume.pdf"
    if not pdf.is_file() or pdf.stat().st_size == 0:
        raise RuntimeError(f"Expected nonempty PDF: {pdf}")
    if profile_name != "master" and page_count(pdf) > 2:
        raise RuntimeError(f"Expected at most 2 pages: {pdf}")
    print(f"Built {pdf}")


if __name__ == "__main__":
    profiles = sorted(discover_profiles())
    themes = sorted(p.stem for p in (ROOT / "themes").glob("*.yaml"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=profiles + ["all"], default="default")
    parser.add_argument("--theme", choices=themes + ["all"], default="all")
    args = parser.parse_args()
    for profile in profiles if args.profile == "all" else [args.profile]:
        for theme in themes if args.theme == "all" else [args.theme]:
            build(profile, theme)
