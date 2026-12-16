#!/usr/bin/env python3
from datetime import date
import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
OEM_DIR = REPO_ROOT / 'public' / 'oem'
OEM_SCHEMA_FILE = REPO_ROOT / 'public' / 'oem.schema.json'
COMPANIES_DIR = REPO_ROOT / 'public' / 'companies'
ROBOTS_DIR = REPO_ROOT / 'public' / 'robots'
OUTPUT_FILE = REPO_ROOT / 'public' / 'oem.json'


def get_git_added_date(filepath):
    """Return the date (YYYY-MM-DD) when this file was first committed to git, or None."""
    try:
        rel = filepath.relative_to(REPO_ROOT)
        result = subprocess.run(
            ['git', 'log', '--diff-filter=A', '--format=%ai', '--', str(rel)],
            cwd=REPO_ROOT, capture_output=True, text=True, check=True
        )
        line = result.stdout.strip().splitlines()
        if line:
            return line[-1].split()[0]
    except Exception:
        pass
    return None


def build_oem():
    """Aggregates all JSON files in public/oem/ into public/oem.json and validates references."""
    if not OEM_DIR.exists():
        print(f"Error: Directory {OEM_DIR} does not exist.")
        sys.exit(1)

    company_ids = {p.stem for p in COMPANIES_DIR.glob('*.json')} if COMPANIES_DIR.exists() else set()
    robot_ids = {p.stem for p in ROBOTS_DIR.glob('*.json')} if ROBOTS_DIR.exists() else set()

    items = []
    json_files = sorted(OEM_DIR.glob('*.json'))
    for filepath in json_files:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                item = json.load(f)

            updated = False
            if 'id' not in item:
                item['id'] = filepath.stem
                updated = True

            if 'db_added' not in item:
                added = get_git_added_date(filepath) or date.today().isoformat()
                item['db_added'] = added
                updated = True
                print(f"  Auto-set db_added={added} for {filepath.name}")

            if updated:
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(item, f, indent=2, ensure_ascii=False)
                    f.write('\n')

            cid = item.get('company_id')
            if company_ids and cid not in company_ids:
                print(f"Error in {filepath.name}: company_id '{cid}' not found in public/companies/")
                sys.exit(1)

            used_in_set = set(item.get('used_in', []))
            for rid in used_in_set:
                if robot_ids and rid not in robot_ids:
                    print(f"Error in {filepath.name}: used_in robot '{rid}' not found in public/robots/")
                    sys.exit(1)

            for rid in item.get('unconfirmed_used_in', []):
                if robot_ids and rid not in robot_ids:
                    print(f"Error in {filepath.name}: unconfirmed_used_in robot '{rid}' not found in public/robots/")
                    sys.exit(1)
                if rid in used_in_set:
                    print(f"Error in {filepath.name}: robot '{rid}' cannot appear in both 'used_in' and 'unconfirmed_used_in'")
                    sys.exit(1)

            items.append(item)
        except Exception as e:
            print(f"Error reading {filepath}: {e}")
            sys.exit(1)

    if OEM_SCHEMA_FILE.exists():
        try:
            import jsonschema
            with open(OEM_SCHEMA_FILE, 'r', encoding='utf-8') as sf:
                schema = json.load(sf)
            validator = jsonschema.Draft202012Validator(schema)
            errors = sorted(validator.iter_errors(items), key=lambda e: list(e.path))
            if errors:
                print(f"Error: OEM subsystems failed schema validation against {OEM_SCHEMA_FILE}:")
                for err in errors[:20]:
                    path = '.'.join(str(p) for p in err.path) or '<root>'
                    print(f"  - {path}: {err.message}")
                sys.exit(1)
        except ImportError:
            pass

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(items, f, indent=2, ensure_ascii=False)
        f.write('\n')
    print(f"Successfully built {OUTPUT_FILE} with {len(items)} OEM subsystems from {OEM_DIR}.")


if __name__ == '__main__':
    build_oem()
