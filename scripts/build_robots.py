from datetime import date
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parent.parent
ROBOTS_DIR = REPO_ROOT / 'public' / 'robots'
ROBOTS_SCHEMA_FILE = REPO_ROOT / 'public' / 'robots.schema.json'
COMPANIES_DIR = REPO_ROOT / 'public' / 'companies'
OUTPUT_FILE = REPO_ROOT / 'public' / 'robots.json'

VALID_INSTALLATION_TYPES = {'commercial', 'clinical_trial', 'research'}
VALID_LINEAGE_RELATIONS = {'successor', 'derived_from', 'architectural_precedent'}
BANNED_LINEAGE_WORDS_RE = re.compile(
    r'\b(copy|copied|copies|clone|cloned|clones|knockoff|knock-off|imitates|imitation|ripoff|rip-off)\b',
    re.IGNORECASE,
)

# Official ISO 3166-1 alpha-2 codes (+ XK for Kosovo if ever needed)
ISO_ALPHA2_CODES = {
    'AD', 'AE', 'AF', 'AG', 'AI', 'AL', 'AM', 'AO', 'AQ', 'AR', 'AS', 'AT',
    'AU', 'AW', 'AX', 'AZ', 'BA', 'BB', 'BD', 'BE', 'BF', 'BG', 'BH', 'BI',
    'BJ', 'BL', 'BM', 'BN', 'BO', 'BQ', 'BR', 'BS', 'BT', 'BV', 'BW', 'BY',
    'BZ', 'CA', 'CC', 'CD', 'CF', 'CG', 'CH', 'CI', 'CK', 'CL', 'CM', 'CN',
    'CO', 'CR', 'CU', 'CV', 'CW', 'CX', 'CY', 'CZ', 'DE', 'DJ', 'DK', 'DM',
    'DO', 'DZ', 'EC', 'EE', 'EG', 'EH', 'ER', 'ES', 'ET', 'FI', 'FJ', 'FK',
    'FM', 'FO', 'FR', 'GA', 'GB', 'GD', 'GE', 'GF', 'GG', 'GH', 'GI', 'GL',
    'GM', 'GN', 'GP', 'GQ', 'GR', 'GS', 'GT', 'GU', 'GW', 'GY', 'HK', 'HM',
    'HN', 'HR', 'HT', 'HU', 'ID', 'IE', 'IL', 'IM', 'IN', 'IO', 'IQ', 'IR',
    'IS', 'IT', 'JE', 'JM', 'JO', 'JP', 'KE', 'KG', 'KH', 'KI', 'KM', 'KN',
    'KP', 'KR', 'KW', 'KY', 'KZ', 'LA', 'LB', 'LC', 'LI', 'LK', 'LR', 'LS',
    'LT', 'LU', 'LV', 'LY', 'MA', 'MC', 'MD', 'ME', 'MF', 'MG', 'MH', 'MK',
    'ML', 'MM', 'MN', 'MO', 'MP', 'MQ', 'MR', 'MS', 'MT', 'MU', 'MV', 'MW',
    'MX', 'MY', 'MZ', 'NA', 'NC', 'NE', 'NF', 'NG', 'NI', 'NL', 'NO', 'NP',
    'NR', 'NU', 'NZ', 'OM', 'PA', 'PE', 'PF', 'PG', 'PH', 'PK', 'PL', 'PM',
    'PN', 'PR', 'PS', 'PT', 'PW', 'PY', 'QA', 'RE', 'RO', 'RS', 'RU', 'RW',
    'SA', 'SB', 'SC', 'SD', 'SE', 'SG', 'SH', 'SI', 'SJ', 'SK', 'SL', 'SM',
    'SN', 'SO', 'SR', 'SS', 'ST', 'SV', 'SX', 'SY', 'SZ', 'TC', 'TD', 'TF',
    'TG', 'TH', 'TJ', 'TK', 'TL', 'TM', 'TN', 'TO', 'TR', 'TT', 'TV', 'TW',
    'TZ', 'UA', 'UG', 'UM', 'US', 'UY', 'UZ', 'VA', 'VC', 'VE', 'VG', 'VI',
    'VN', 'VU', 'WF', 'WS', 'XK', 'YE', 'YT', 'ZA', 'ZM', 'ZW',
}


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
            return line[-1].split()[0]  # YYYY-MM-DD
    except Exception:
        pass
    return None


def _is_http_url(value):
    if not isinstance(value, str) or not value.strip():
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme in ('http', 'https') and bool(parsed.netloc)


def _load_company_founded_by_robot():
    """Map robot_id -> manufacturer's founded_year (int) as fallback chronological bound."""
    mapping = {}
    if not COMPANIES_DIR.exists():
        return mapping
    for cpath in COMPANIES_DIR.glob('*.json'):
        try:
            comp = json.loads(cpath.read_text(encoding='utf-8'))
            founded = comp.get('founded_year')
            founded_int = int(founded) if founded is not None else None
            if founded_int is None:
                continue
            for rid in comp.get('robots', []):
                mapping[rid] = founded_int
        except Exception:
            continue
    return mapping


def validate_installations(robot, filepath, company_founded_by_robot=None):
    """Validate `installations` entries on a robot.

    Enforces:
    - Each entry is an object with required `country_code`, `year`, and `url`.
    - `country_code` is a valid uppercase ISO 3166-1 alpha-2 code.
    - At most one entry per `country_code` per robot (first known installation only).
    - `year` is an integer >= robot `introduction_year` (or manufacturer `founded_year` fallback)
      and <= current year.
    - `url` (and optional `archive_url`) is a valid http(s) URL.
    - Optional `type` is one of commercial, clinical_trial, research.
    """
    installations = robot.get('installations')
    if installations is None:
        return []

    errors = []
    rid = robot.get('id', filepath.stem)
    if not isinstance(installations, list):
        return [f"{filepath.name} ({rid}): 'installations' must be an array"]

    intro_year = robot.get('introduction_year')
    intro_year_int = int(intro_year) if isinstance(intro_year, int) and not isinstance(intro_year, bool) else None
    fallback_year = (company_founded_by_robot or {}).get(rid)
    min_year = intro_year_int if intro_year_int is not None else fallback_year
    min_year_label = 'introduction_year' if intro_year_int is not None else 'company founded_year'
    max_year = date.today().year

    seen_countries = {}
    allowed_keys = {'country_code', 'year', 'url', 'type', 'archive_url'}

    for idx, entry in enumerate(installations):
        prefix = f"{filepath.name} ({rid}) installations[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{prefix}: entry must be an object")
            continue

        unknown = set(entry.keys()) - allowed_keys
        if unknown:
            errors.append(f"{prefix}: unexpected field(s): {', '.join(sorted(unknown))}")

        cc = entry.get('country_code')
        if not isinstance(cc, str) or cc not in ISO_ALPHA2_CODES:
            errors.append(
                f"{prefix}: invalid country_code {cc!r} (must be uppercase ISO 3166-1 alpha-2, e.g. 'US', 'DE', 'GB')"
            )
        else:
            if cc in seen_countries:
                errors.append(
                    f"{prefix}: duplicate country_code '{cc}' (already listed at index {seen_countries[cc]}; keep only the first known installation per country)"
                )
            else:
                seen_countries[cc] = idx

        yr = entry.get('year')
        if not isinstance(yr, int) or isinstance(yr, bool):
            errors.append(f"{prefix}: 'year' must be an integer (got {yr!r})")
        else:
            if min_year is not None and yr < min_year:
                errors.append(
                    f"{prefix}: installation year {yr} precedes robot {min_year_label} ({min_year})"
                )
            if yr > max_year:
                errors.append(
                    f"{prefix}: installation year {yr} is in the future (current year: {max_year})"
                )

        url = entry.get('url')
        if not _is_http_url(url):
            errors.append(f"{prefix}: 'url' must be a valid http(s) URL (got {url!r})")

        inst_type = entry.get('type')
        if inst_type is not None and inst_type not in VALID_INSTALLATION_TYPES:
            errors.append(
                f"{prefix}: invalid type {inst_type!r} (allowed: {', '.join(sorted(VALID_INSTALLATION_TYPES))})"
            )

        archive_url = entry.get('archive_url')
        if archive_url is not None and not _is_http_url(archive_url):
            errors.append(f"{prefix}: 'archive_url' must be a valid http(s) URL (got {archive_url!r})")

    return errors


def validate_lineage(robots):
    """Validate directional `lineage` links across all robots and check prose forward-links.

    Enforces:
    - Each `lineage` entry has required `robot_id`, `relation`, and `note` (no extra fields).
    - `relation` is one of successor, derived_from, architectural_precedent.
    - `robot_id` exists in public/robots/, is not self, and is not duplicated on the same robot.
    - Chronological directionality: target.introduction_year <= source.introduction_year.
    - Neutral tone: `note` must not use accusatory words (copy, clone, knockoff, etc.).
    - Acyclicity (DAG): no cycles across `lineage` edges (e.g. same-year A <-> B).
    """
    errors = []
    robots_by_id = {r.get('id'): r for r in robots if r.get('id')}
    allowed_keys = {'robot_id', 'relation', 'note'}
    adj = {rid: [] for rid in robots_by_id}

    for robot in robots:
        rid = robot.get('id', '<unknown>')
        src_year = robot.get('introduction_year')
        src_year_int = src_year if isinstance(src_year, int) and not isinstance(src_year, bool) else None

        # Warn if prose description links forward in time to a newer robot
        desc = robot.get('description') or ''
        for m in re.finditer(r'\[([^\]]+)\]\(/robot/([A-Za-z0-9_.&]+)\)', desc):
            tid = m.group(2)
            if tid == rid:
                continue
            target_robot = robots_by_id.get(tid)
            if not target_robot:
                errors.append(f"{rid}.json description: broken internal link '/robot/{tid}'")
                continue
            tgt_year = target_robot.get('introduction_year')
            tgt_year_int = tgt_year if isinstance(tgt_year, int) and not isinstance(tgt_year, bool) else None
            if src_year_int is not None and tgt_year_int is not None and tgt_year_int > src_year_int:
                print(
                    f"  [Lineage Consistency Warning] {rid}.json ({src_year_int}) links forward in prose "
                    f"to newer robot /robot/{tid} ({tgt_year_int}); place links on the newer device instead."
                )

        lineage = robot.get('lineage')
        if lineage is None:
            continue
        if not isinstance(lineage, list):
            errors.append(f"{rid}.json: 'lineage' must be an array")
            continue

        seen_targets = set()
        for idx, entry in enumerate(lineage):
            prefix = f"{rid}.json lineage[{idx}]"
            if not isinstance(entry, dict):
                errors.append(f"{prefix}: entry must be an object")
                continue

            unknown = set(entry.keys()) - allowed_keys
            if unknown:
                errors.append(f"{prefix}: unexpected field(s): {', '.join(sorted(unknown))}")

            tid = entry.get('robot_id')
            if not isinstance(tid, str) or not tid.strip():
                errors.append(f"{prefix}: 'robot_id' must be a non-empty string")
                continue
            if tid == rid:
                errors.append(f"{prefix}: robot cannot reference itself ('{rid}')")
                continue
            if tid in seen_targets:
                errors.append(f"{prefix}: duplicate lineage target '{tid}'")
                continue
            seen_targets.add(tid)

            target_robot = robots_by_id.get(tid)
            if not target_robot:
                errors.append(f"{prefix}: unknown robot_id '{tid}' (not found in public/robots/)")
                continue

            adj[rid].append(tid)

            tgt_year = target_robot.get('introduction_year')
            tgt_year_int = tgt_year if isinstance(tgt_year, int) and not isinstance(tgt_year, bool) else None
            if src_year_int is not None and tgt_year_int is not None and tgt_year_int > src_year_int:
                errors.append(
                    f"{prefix}: chronological violation — '{rid}' ({src_year_int}) cannot reference "
                    f"newer robot '{tid}' ({tgt_year_int}); always place lineage links on the newer device"
                )

            rel = entry.get('relation')
            if rel not in VALID_LINEAGE_RELATIONS:
                errors.append(
                    f"{prefix}: invalid relation {rel!r} (allowed: {', '.join(sorted(VALID_LINEAGE_RELATIONS))})"
                )

            note = entry.get('note')
            if not isinstance(note, str) or not note.strip():
                errors.append(f"{prefix}: 'note' must be a non-empty string")
            else:
                bad_match = BANNED_LINEAGE_WORDS_RE.search(note)
                if bad_match:
                    errors.append(
                        f"{prefix}: non-neutral term {bad_match.group(0)!r} in note; describe shared physical mechanisms objectively"
                    )

    # Cycle check (DFS 3-color)
    state = {rid: 0 for rid in robots_by_id}
    for start in robots_by_id:
        if state[start] != 0:
            continue
        stack = [(start, 0)]
        state[start] = 1
        path = [start]
        while stack:
            node, idx = stack[-1]
            neighbors = adj.get(node, [])
            if idx < len(neighbors):
                stack[-1] = (node, idx + 1)
                nxt = neighbors[idx]
                if state.get(nxt) == 1:
                    cycle_start = path.index(nxt) if nxt in path else 0
                    cycle_str = ' -> '.join(path[cycle_start:] + [nxt])
                    errors.append(f"lineage cycle detected: {cycle_str}")
                elif state.get(nxt) == 0:
                    state[nxt] = 1
                    path.append(nxt)
                    stack.append((nxt, 0))
            else:
                state[node] = 2
                stack.pop()
                path.pop()

    return errors


def build_robots():
    """Aggregates all JSON files in public/robots/ into public/robots.json.

    Auto-injects `db_added` (YYYY-MM-DD) for any robot missing the field,
    sourced from the file's first Git commit date, and validates `installations` and `lineage`.
    """
    if not ROBOTS_DIR.exists():
        print(f"Error: Directory {ROBOTS_DIR} does not exist.")
        sys.exit(1)

    company_founded_by_robot = _load_company_founded_by_robot()
    robots = []
    validation_errors = []
    json_files = sorted(ROBOTS_DIR.glob('*.json'))

    for filepath in json_files:
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                robot = json.load(f)
            # Auto-inject db_added if missing (git add date, or today for new untracked files)
            if 'db_added' not in robot:
                added = get_git_added_date(filepath) or date.today().isoformat()
                robot['db_added'] = added
                with open(filepath, 'w', encoding='utf-8') as f:
                    json.dump(robot, f, indent=2, ensure_ascii=False)
                    f.write('\n')
                print(f"  Auto-set db_added={added} for {filepath.name}")

            validation_errors.extend(
                validate_installations(robot, filepath, company_founded_by_robot)
            )
            robots.append(robot)
        except Exception as e:
            print(f"Error reading {filepath}: {e}")
            sys.exit(1)

    validation_errors.extend(validate_lineage(robots))

    if validation_errors:
        print(f"\n✗ Robot validation failed ({len(validation_errors)} error(s)):")
        for err in validation_errors:
            print(f"  - {err}")
        sys.exit(1)

    if ROBOTS_SCHEMA_FILE.exists():
        try:
            import jsonschema
            with open(ROBOTS_SCHEMA_FILE, 'r', encoding='utf-8') as sf:
                schema = json.load(sf)
            validator = jsonschema.Draft202012Validator(schema)
            errors = sorted(validator.iter_errors(robots), key=lambda e: list(e.path))
            if errors:
                print(f"Error: Robots failed schema validation against {ROBOTS_SCHEMA_FILE}:")
                for err in errors[:20]:
                    path = '.'.join(str(p) for p in err.path) or '<root>'
                    print(f"  - {path}: {err.message}")
                sys.exit(1)
        except ImportError:
            pass

    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        json.dump(robots, f, indent=2, ensure_ascii=False)
        f.write('\n')
    print(f"Successfully built {OUTPUT_FILE} with {len(robots)} robots from {ROBOTS_DIR}.")


def split_robots():
    """Splits public/robots.json into individual files in public/robots/<id>.json."""
    if not OUTPUT_FILE.exists():
        print(f"Error: File {OUTPUT_FILE} does not exist.")
        sys.exit(1)

    ROBOTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
        robots = json.load(f)

    count = 0
    for robot in robots:
        robot_id = robot.get('id')
        if not robot_id:
            print(f"Warning: robot missing 'id': {robot.get('name')}")
            continue
        file_path = ROBOTS_DIR / f"{robot_id}.json"
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(robot, f, indent=2, ensure_ascii=False)
            f.write('\n')
        count += 1

    print(f"Successfully split {count} robots into {ROBOTS_DIR}.")


if __name__ == '__main__':
    if '--split' in sys.argv:
        split_robots()
    else:
        build_robots()
