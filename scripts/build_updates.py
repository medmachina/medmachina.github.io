#!/usr/bin/env python3
from __future__ import annotations
"""
build_updates.py

Generates public/updates.json combining:
1. New robots added (from public/robots/*.json `db_added`).
2. New companies added (from public/companies/*.json `db_added`).
3. Targeted updates to existing robot/company/relationship data (from `git log`).
4. Notable site features (user-facing `feat:` commits touching `src/`).

Runs automatically as part of `npm run dev` and `npm run build`.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
ROBOTS_DIR = REPO_ROOT / 'public' / 'robots'
OEM_DIR = REPO_ROOT / 'public' / 'oem'
COMPANIES_DIR = REPO_ROOT / 'public' / 'companies'
OUTPUT_FILE = REPO_ROOT / 'public' / 'updates.json'
GITHUB_COMMIT_BASE = 'https://github.com/medmachina/medmachina.github.io/commit'

# Commits to ignore as housekeeping / bulk maintenance / non-user-facing
SKIP_SUBJECT_RE = re.compile(
    r'^(?:merge\b|chore\b|ci\b|docs\b|style\b|refactor\b|test\b|build\b|'
    r'wip\b|revert\b)|'
    r'\b(?:sitemap|robots\.txt|db_added|schema|og:image|twitter card|seo|prerender|'
    r'gitignore|readme|agents\.md|add-robot skill|github star|whitespace|lint|typo|'
    r'package-lock|favicon|normalize .* name)\b',
    re.I,
)

CONVENTIONAL_PREFIX_RE = re.compile(r'^(?:feat|fix|data|docs|perf|update)(?:\([^)]+\))?:\s*', re.I)
MD_LINK_RE = re.compile(r'\[([^\]]+)\]\([^)]+\)')


def strip_markdown(text: str) -> str:
    if not text:
        return ''
    text = MD_LINK_RE.sub(r'\1', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def first_sentence(text: str, max_len: int = 190) -> str:
    plain = strip_markdown(text)
    if not plain:
        return ''
    # Split on sentence boundary while avoiding common abbreviations (e.g. Inc., Dr., U.S., Co., Ltd.)
    m = re.search(r'(?<!\bInc)(?<!\bDr)(?<!\bCo)(?<!\bLtd)(?<!\bSt)(?<!\bU\.S)\.\s+(?=[A-Z0-9])', plain)
    sent = plain[:m.start() + 1] if m else plain
    if len(sent) > max_len:
        sent = sent[:max_len - 1].rsplit(' ', 1)[0].rstrip(' ,;:') + '…'
    return sent


def clean_commit_title(subject: str) -> str:
    cleaned = CONVENTIONAL_PREFIX_RE.sub('', subject.strip())
    if not cleaned:
        return subject.strip()
    return cleaned[0].upper() + cleaned[1:]


def infer_feature_route(files: list[str]) -> str | None:
    joined = ' '.join(files)
    if 'ResourcesView.vue' in joined:
        return '/resources'
    if 'OemView.vue' in joined or 'OemDetail.vue' in joined:
        return '/oem'
    if 'MapView.vue' in joined:
        return '/map'
    if 'UpdatesView.vue' in joined:
        return '/updates'
    if 'Publications.vue' in joined:
        return '/publications'
    if 'Links.vue' in joined:
        return '/links'
    if 'HowToContribute.vue' in joined:
        return '/contribute'
    if 'CompanyTimeGraph.vue' in joined or 'CompaniesComponent.vue' in joined:
        return '/companies'
    return None


def parse_git_commits(robots_by_id: dict, companies_by_id: dict, max_commits: int = 250) -> list[dict]:
    """Extract targeted data updates and notable site features from git history."""
    try:
        res = subprocess.run(
            [
                'git', 'log', f'-n{max_commits}',
                '--date=short',
                '--name-status',
                '--format=COMMIT|%H|%cd|%s',
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
    except Exception as e:
        print(f"Warning: could not read git log for updates feed: {e}")
        return []

    commits = []
    current = None
    for raw_line in res.stdout.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith('COMMIT|'):
            if current:
                commits.append(current)
            parts = line.split('|', 3)
            if len(parts) == 4:
                current = {
                    'hash': parts[1],
                    'date': parts[2],
                    'subject': parts[3],
                    'files': [],
                }
            else:
                current = None
        elif current is not None and '\t' in raw_line:
            cols = raw_line.split('\t')
            status = cols[0].strip()
            path = cols[-1].strip()
            current['files'].append((status, path))
    if current:
        commits.append(current)

    entries = []
    for c in commits:
        subject = c['subject']
        commit_date = c['date']
        commit_hash = c['hash']
        short_hash = commit_hash[:7]

        if SKIP_SUBJECT_RE.search(subject):
            continue

        added_robots = []
        mod_robots = []
        added_companies = []
        mod_companies = []
        rel_files = []
        src_files = []

        for st, fpath in c['files']:
            if fpath.startswith('public/robots/') and fpath.endswith('.json'):
                rid = Path(fpath).stem
                if st.startswith('A'):
                    added_robots.append(rid)
                elif st.startswith('M'):
                    mod_robots.append(rid)
            elif fpath.startswith('public/companies/') and fpath.endswith('.json'):
                cid = Path(fpath).stem
                if st.startswith('A'):
                    added_companies.append(cid)
                elif st.startswith('M'):
                    mod_companies.append(cid)
            elif fpath.startswith('public/relationships/') and fpath.endswith('.json'):
                rel_files.append(Path(fpath).stem)
            elif fpath.startswith('src/components/') or fpath == 'src/router.js':
                src_files.append(fpath)

        # 1. Notable user-facing site features (`feat:` touching Vue components / router)
        is_feat = bool(re.match(r'^feat(?:\([^)]+\))?:', subject, re.I))
        touches_ui = len(src_files) > 0
        # Exclude data-addition commits that didn't touch UI components
        if is_feat and touches_ui:
            route = infer_feature_route(src_files)
            entries.append({
                'id': f'feature:{short_hash}',
                'date': commit_date,
                'kind': 'site_feature',
                'title': clean_commit_title(subject),
                'route': route,
                'commit_hash': short_hash,
                'commit_url': f'{GITHUB_COMMIT_BASE}/{commit_hash}',
                'links': [],
            })
            continue

        # 2. Targeted updates to existing robots / companies / relationships
        # Skip commits that only add brand-new robots/companies (already represented by `db_added` entries)
        # Skip bulk/mass updates touching > 6 robot or company files
        total_data_touched = len(mod_robots) + len(mod_companies) + len(added_robots) + len(added_companies)
        if total_data_touched == 0 and not rel_files:
            continue
        if len(mod_robots) > 6 or len(mod_companies) > 6:
            continue

        # Collect existing entities modified after their `db_added` date
        links = []
        seen_routes = set()
        for rid in mod_robots:
            r = robots_by_id.get(rid)
            if not r:
                continue
            if r.get('db_added') == commit_date:
                continue
            route = f'/robot/{rid}'
            if route not in seen_routes:
                seen_routes.add(route)
                links.append({'label': r['name'], 'to': route, 'kind': 'robot'})

        for cid in mod_companies:
            comp = companies_by_id.get(cid)
            if not comp:
                continue
            if comp.get('db_added') == commit_date:
                continue
            # Skip company edits whose only purpose was adding a newly created robot in the same commit
            if added_robots and not mod_robots and not rel_files and len(mod_companies) <= len(added_robots):
                continue
            route = f'/company/{cid}'
            if route not in seen_routes:
                seen_routes.add(route)
                links.append({'label': comp['name'], 'to': route, 'kind': 'company'})

        if not links:
            continue

        entries.append({
            'id': f'update:{short_hash}',
            'date': commit_date,
            'kind': 'data_update',
            'title': clean_commit_title(subject),
            'commit_hash': short_hash,
            'commit_url': f'{GITHUB_COMMIT_BASE}/{commit_hash}',
            'links': links,
        })

    return entries


def build_updates():
    if not ROBOTS_DIR.exists() or not COMPANIES_DIR.exists():
        print('Error: public/robots or public/companies directory missing.')
        sys.exit(1)

    robots_by_id = {}
    for p in sorted(ROBOTS_DIR.glob('*.json')):
        r = json.loads(p.read_text(encoding='utf-8'))
        robots_by_id[r['id']] = r

    oem_by_id = {}
    if OEM_DIR.exists():
        for p in sorted(OEM_DIR.glob('*.json')):
            o = json.loads(p.read_text(encoding='utf-8'))
            oem_by_id[o['id']] = o

    companies_by_id = {}
    company_by_robot_id = {}
    for p in sorted(COMPANIES_DIR.glob('*.json')):
        c = json.loads(p.read_text(encoding='utf-8'))
        companies_by_id[c['id']] = c
        for rid in c.get('robots', []):
            company_by_robot_id[rid] = c

    entries = []

    # 1. New robots from db_added
    for rid, r in robots_by_id.items():
        added = r.get('db_added')
        if not added:
            continue
        comp = company_by_robot_id.get(rid)
        photos = r.get('photos') or []
        photo_url = photos[0].get('url') if photos and isinstance(photos[0], dict) else None
        entries.append({
            'id': f'robot:{rid}',
            'date': added,
            'kind': 'new_robot',
            'title': r['name'],
            'route': f'/robot/{rid}',
            'company_name': comp['name'] if comp else None,
            'company_route': f"/company/{comp['id']}" if comp else None,
            'categories': r.get('categories', []),
            'introduction_year': r.get('introduction_year'),
            'summary': first_sentence(r.get('description', '')),
            'photo_url': photo_url,
        })

    # 1b. New OEM subsystems from db_added
    for oid, o in oem_by_id.items():
        added = o.get('db_added')
        if not added:
            continue
        comp = companies_by_id.get(o.get('company_id'))
        photos = o.get('photos') or []
        photo_url = photos[0].get('url') if photos and isinstance(photos[0], dict) else None
        entries.append({
            'id': f'oem:{oid}',
            'date': added,
            'kind': 'new_oem',
            'title': o['name'],
            'route': f'/oem/{oid}',
            'company_name': comp['name'] if comp else None,
            'company_route': f"/company/{comp['id']}" if comp else None,
            'categories': [o['subsystem_type']] if o.get('subsystem_type') else [],
            'introduction_year': o.get('introduction_year'),
            'summary': first_sentence(o.get('description', '')),
            'photo_url': photo_url,
        })

    # 2. New companies from db_added
    for cid, c in companies_by_id.items():
        added = c.get('db_added')
        if not added:
            continue
        loc_city = (c.get('location') or {}).get('city')
        location_str = f"{loc_city}, {c['country']}" if loc_city else c.get('country', '')
        entity_links = [
            {'label': robots_by_id[rid]['name'], 'to': f'/robot/{rid}', 'kind': 'robot'}
            for rid in c.get('robots', [])
            if rid in robots_by_id
        ]
        entity_links.extend(
            {'label': oem_by_id[oid]['name'], 'to': f'/oem/{oid}', 'kind': 'oem'}
            for oid in c.get('oem_subsystems', [])
            if oid in oem_by_id
        )
        entries.append({
            'id': f'company:{cid}',
            'date': added,
            'kind': 'new_company',
            'title': c['name'],
            'route': f'/company/{cid}',
            'location': location_str,
            'founded_year': c.get('founded_year'),
            'status': (c.get('status') or {}).get('state', 'active'),
            'summary': first_sentence(c.get('description', '')),
            'links': entity_links,
        })

    # 3. Targeted data updates & notable site features from git history
    entries.extend(parse_git_commits(robots_by_id, companies_by_id))

    kind_rank = {
        'site_feature': 0,
        'data_update': 1,
        'new_robot': 2,
        'new_company': 3,
        'new_oem': 4,
    }
    entries.sort(key=lambda e: (kind_rank.get(e.get('kind'), 9), e.get('title', '').lower()))
    entries.sort(key=lambda e: e.get('date', ''), reverse=True)

    OUTPUT_FILE.write_text(json.dumps(entries, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    counts = {}
    for e in entries:
        counts[e['kind']] = counts.get(e['kind'], 0) + 1
    print(f"Successfully built {OUTPUT_FILE} with {len(entries)} updates ({counts}).")


if __name__ == '__main__':
    build_updates()
