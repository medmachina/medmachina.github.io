#!/usr/bin/env python3
"""
audit_staleness.py

Audits Med Machina robot and company records for staleness, missing lifecycle/regulatory
metadata, and broken/redirecting company domains, emitting a tiered refresh queue.

Freshness timestamps are stored separately in scripts/refresh_state.json (never bundled
into public/ or used by the UI) so verifying "no change" never creates noisy diffs in
public/companies/*.json or public/robots/*.json.

Usage:
    python3 scripts/audit_staleness.py --tier 1 --check-domains
    python3 scripts/audit_staleness.py --tier 2 --older-than-days 90 --limit 20
    python3 scripts/audit_staleness.py --mark-checked robot:agilis_intilume company:agilis_robotics --note "Verified Q4 2026"
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime
import json
from pathlib import Path
import subprocess
import sys
from typing import Any
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parent.parent
ROBOTS_DIR = REPO_ROOT / 'public' / 'robots'
COMPANIES_DIR = REPO_ROOT / 'public' / 'companies'
STATE_FILE = REPO_ROOT / 'scripts' / 'refresh_state.json'

TERMINAL_COMPANY_STATES = {'acquired', 'merged', 'defunct', 'liquidated'}
TERMINAL_ROBOT_STATUSES = {'discontinued', 'development_halted'}
SKIP_DOMAIN_HOSTS = {'linkedin.com', 'wikipedia.org', 'web.archive.org', 'archive.org'}
LOCALE_SUBDOMAINS = {'www', 'en', 'us', 'de', 'fr', 'eu', 'cn', 'jp', 'kr', 'global', 'uk', 'es', 'it', 'pt', 'ar', 'ru', 'ja', 'ko', 'vn', 'tr', 'zh'}
SECOND_LEVEL_TLDS = {'co', 'com', 'org', 'net', 'ac', 'gov', 'edu', 'ne', 'or'}

BROWSER_UA = (
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
    'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
)


def load_state() -> dict[str, dict[str, Any]]:
    if not STATE_FILE.exists():
        return {'robots': {}, 'companies': {}}
    try:
        data = json.loads(STATE_FILE.read_text(encoding='utf-8'))
        return {
            'robots': data.get('robots') if isinstance(data.get('robots'), dict) else {},
            'companies': data.get('companies') if isinstance(data.get('companies'), dict) else {},
        }
    except Exception:
        return {'robots': {}, 'companies': {}}


def save_state(state: dict[str, dict[str, Any]]) -> None:
    STATE_FILE.write_text(
        json.dumps(state, indent=2, ensure_ascii=False, sort_keys=True) + '\n',
        encoding='utf-8',
    )


def load_git_last_dates() -> dict[str, str]:
    """Return {relative_path: YYYY-MM-DD} of the most recent commit touching each file."""
    dates: dict[str, str] = {}
    try:
        res = subprocess.run(
            ['git', 'log', '--date=short', '--name-only', '--format=COMMIT|%cd', '--', 'public/robots', 'public/companies'],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        current_date = ''
        for line in res.stdout.splitlines():
            if line.startswith('COMMIT|'):
                current_date = line.split('|', 1)[1].strip()
            elif line.strip() and current_date:
                path = line.strip()
                if path not in dates:
                    dates[path] = current_date
    except Exception:
        pass
    return dates


def parse_iso_date(val: str | None) -> date | None:
    if not val or not isinstance(val, str):
        return None
    try:
        return datetime.strptime(val.strip()[:10], '%Y-%m-%d').date()
    except ValueError:
        return None


def effective_last_checked(
    entity_type: str,
    entity_id: str,
    rel_path: str,
    data: dict[str, Any],
    state: dict[str, dict[str, Any]],
    git_dates: dict[str, str],
) -> tuple[str, str]:
    """Return (YYYY-MM-DD or 'unknown', source_label)."""
    state_entry = state.get(entity_type, {}).get(entity_id)
    if isinstance(state_entry, dict) and parse_iso_date(state_entry.get('last_checked')):
        return state_entry['last_checked'][:10], 'refresh_state'

    candidates: list[tuple[date, str, str]] = []
    gd = parse_iso_date(git_dates.get(rel_path))
    if gd:
        candidates.append((gd, gd.isoformat(), 'git'))
    da = parse_iso_date(data.get('db_added'))
    if da:
        candidates.append((da, da.isoformat(), 'db_added'))
    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        return candidates[0][1], candidates[0][2]
    return '1970-01-01', 'unknown'


def registrable_domain(url: str) -> str:
    host = (urlparse(url).hostname or '').lower().strip('.')
    if not host:
        return ''
    parts = host.split('.')
    while len(parts) > 2 and parts[0] in LOCALE_SUBDOMAINS:
        parts = parts[1:]
    if len(parts) >= 3 and len(parts[-1]) == 2 and parts[-2] in SECOND_LEVEL_TLDS:
        return '.'.join(parts[-3:])
    if len(parts) >= 2:
        return '.'.join(parts[-2:])
    return host


def pick_primary_url(company: dict[str, Any]) -> str:
    urls = company.get('urls') or []
    candidates = [u.get('url', '').strip() for u in urls if isinstance(u, dict) and u.get('url')]
    for u in candidates:
        dom = registrable_domain(u)
        if dom and dom not in SKIP_DOMAIN_HOSTS:
            return u
    return candidates[0] if candidates else ''


def check_domain(company_id: str, url: str) -> dict[str, str]:
    if not url:
        return {'company_id': company_id, 'url': '', 'status': 'NO_URL', 'http_code': '000', 'effective_url': ''}

    dom = registrable_domain(url)
    if dom in SKIP_DOMAIN_HOSTS:
        return {'company_id': company_id, 'url': url, 'status': 'SKIPPED', 'http_code': '-', 'effective_url': url}

    def run_curl(head_only: bool) -> tuple[str, str]:
        cmd = [
            'curl', '-sL', '--max-time', '8', '-o', '/dev/null',
            '-w', '%{http_code}|%{url_effective}',
            '-A', BROWSER_UA,
        ]
        if head_only:
            cmd.append('-I')
        cmd.append(url)
        p = subprocess.run(cmd, capture_output=True, text=True)
        out = p.stdout.strip()
        code, _, eff = out.partition('|')
        return code or '000', eff or url

    code, eff_url = run_curl(head_only=True)
    if code in ('000', '405', '501', '400'):
        code, eff_url = run_curl(head_only=False)

    try:
        code_int = int(code)
    except ValueError:
        code_int = 0

    if code_int in (403, 429):
        status = 'WAF_BLOCKED'
    elif code_int == 0 or code_int >= 400:
        status = 'DEAD'
    else:
        orig_dom = registrable_domain(url)
        eff_dom = registrable_domain(eff_url)
        status = 'REDIRECT' if (orig_dom and eff_dom and orig_dom != eff_dom) else 'OK'

    return {
        'company_id': company_id,
        'url': url,
        'status': status,
        'http_code': code,
        'effective_url': eff_url,
    }


def cmd_mark_checked(items: list[str], note: str | None) -> int:
    state = load_state()
    today = date.today().isoformat()
    updated = 0
    for item in items:
        if ':' not in item:
            print(f"Skipping invalid target '{item}' (expected robot:<id> or company:<id>)", file=sys.stderr)
            continue
        kind, entity_id = item.split(':', 1)
        kind = kind.strip().lower()
        entity_id = entity_id.strip()
        bucket = 'robots' if kind in ('robot', 'robots') else ('companies' if kind in ('company', 'companies') else '')
        if not bucket or not entity_id:
            print(f"Skipping invalid target '{item}'", file=sys.stderr)
            continue
        entry: dict[str, Any] = {'last_checked': today}
        if note:
            entry['note'] = note
        state[bucket][entity_id] = entry
        updated += 1
    save_state(state)
    print(f"Marked {updated} item(s) checked on {today} in {STATE_FILE.relative_to(REPO_ROOT)}.")
    return 0


def build_report(args: argparse.Namespace) -> dict[str, Any]:
    today = date.today()
    state = load_state()
    git_dates = load_git_last_dates()

    robots = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(ROBOTS_DIR.glob('*.json'))]
    companies = [json.loads(p.read_text(encoding='utf-8')) for p in sorted(COMPANIES_DIR.glob('*.json'))]
    robots_by_id = {r['id']: r for r in robots}

    # Optional concurrent domain checks for active/restructuring companies
    domain_results: dict[str, dict[str, str]] = {}
    if args.check_domains and args.entity in ('companies', 'both'):
        to_check = [
            (c['id'], pick_primary_url(c))
            for c in companies
            if ((c.get('status') or {}).get('state', 'active') not in TERMINAL_COMPANY_STATES)
        ]
        with ThreadPoolExecutor(max_workers=12) as ex:
            futs = [ex.submit(check_domain, cid, url) for cid, url in to_check]
            for fut in as_completed(futs):
                res = fut.result()
                domain_results[res['company_id']] = res

    company_rows: list[dict[str, Any]] = []
    for c in companies:
        cid = c['id']
        c_state = (c.get('status') or {}).get('state') or 'active'
        rel_path = f'public/companies/{cid}.json'
        last_checked, date_src = effective_last_checked('companies', cid, rel_path, c, state, git_dates)
        lc_date = parse_iso_date(last_checked)
        days_stale = (today - lc_date).days if lc_date else 99999

        dom_info = domain_results.get(cid, {})
        dom_status = dom_info.get('status', 'NOT_CHECKED')

        owned_premarket = [
            rid for rid in (c.get('robots') or [])
            if ((robots_by_id.get(rid) or {}).get('lifecycle') or {}).get('status') == 'premarket'
        ]

        reasons: list[str] = []
        if c_state in TERMINAL_COMPANY_STATES:
            tier = 3
            reasons.append(f'terminal:{c_state}')
        else:
            if c_state == 'restructuring':
                reasons.append('restructuring')
            if dom_status in ('DEAD', 'REDIRECT'):
                reasons.append(f'domain_{dom_status.lower()}({dom_info.get("http_code")})')
            if owned_premarket:
                reasons.append(f'premarket_robot({",".join(owned_premarket)})')
            tier = 1 if reasons else 2
            if tier == 2:
                reasons.append('active_periodic')

        if args.tier != 'all' and str(tier) != str(args.tier):
            continue
        # Always surface DEAD/REDIRECT/restructuring in Tier 1 regardless of --older-than-days; apply age filter otherwise
        urgent_domain = dom_status in ('DEAD', 'REDIRECT') or c_state == 'restructuring'
        if args.older_than_days and days_stale < args.older_than_days and not urgent_domain:
            continue

        priority = 0 if dom_status == 'DEAD' else (1 if dom_status == 'REDIRECT' else (2 if c_state == 'restructuring' else 3))
        company_rows.append({
            'id': cid,
            'name': c.get('name', cid),
            'tier': tier,
            'status': c_state,
            'last_checked': last_checked,
            'date_source': date_src,
            'days_stale': days_stale,
            'domain_status': dom_status,
            'http_code': dom_info.get('http_code', ''),
            'url': dom_info.get('url') or pick_primary_url(c),
            'effective_url': dom_info.get('effective_url', ''),
            'reasons': reasons,
            '_priority': priority,
        })

    company_rows.sort(key=lambda r: (r['tier'], r['_priority'], -r['days_stale'], r['id']))
    for r in company_rows:
        r.pop('_priority', None)
    if args.limit and args.limit > 0:
        company_rows = company_rows[:args.limit]

    robot_rows: list[dict[str, Any]] = []
    for r in robots:
        rid = r['id']
        lc_status = (r.get('lifecycle') or {}).get('status') or 'unspecified'
        reg_count = len(r.get('regulatory') or [])
        inst_count = len(r.get('installations') or [])
        rel_path = f'public/robots/{rid}.json'
        last_checked, date_src = effective_last_checked('robots', rid, rel_path, r, state, git_dates)
        lc_date = parse_iso_date(last_checked)
        days_stale = (today - lc_date).days if lc_date else 99999

        reasons = []
        if lc_status in TERMINAL_ROBOT_STATUSES:
            tier = 3
            reasons.append(f'terminal:{lc_status}')
        elif lc_status == 'premarket':
            tier = 1
            reasons.append('premarket')
        elif lc_status == 'unspecified' and reg_count == 0:
            tier = 1
            reasons.append('missing_lifecycle+regulatory')
        else:
            tier = 2
            if lc_status == 'unspecified':
                reasons.append('missing_lifecycle')
            else:
                reasons.append('active_periodic')

        if args.tier != 'all' and str(tier) != str(args.tier):
            continue
        if args.older_than_days and days_stale < args.older_than_days:
            continue

        priority = 0 if lc_status == 'premarket' else (1 if lc_status == 'unspecified' else 2)
        robot_rows.append({
            'id': rid,
            'name': r.get('name', rid),
            'tier': tier,
            'lifecycle': lc_status,
            'regulatory_count': reg_count,
            'installations_count': inst_count,
            'last_checked': last_checked,
            'date_source': date_src,
            'days_stale': days_stale,
            'reasons': reasons,
            '_priority': priority,
        })

    robot_rows.sort(key=lambda r: (r['tier'], r['_priority'], -r['days_stale'], r['id']))
    for r in robot_rows:
        r.pop('_priority', None)
    if args.limit and args.limit > 0:
        robot_rows = robot_rows[:args.limit]

    return {
        'generated_on': today.isoformat(),
        'tier_filter': args.tier,
        'summary': {
            'total_companies': len(companies),
            'total_robots': len(robots),
            'matched_companies': len(company_rows) if args.entity in ('companies', 'both') else 0,
            'matched_robots': len(robot_rows) if args.entity in ('robots', 'both') else 0,
            'domain_dead': sum(1 for v in domain_results.values() if v['status'] == 'DEAD'),
            'domain_redirect': sum(1 for v in domain_results.values() if v['status'] == 'REDIRECT'),
            'domain_waf_blocked': sum(1 for v in domain_results.values() if v['status'] == 'WAF_BLOCKED'),
            'domain_ok': sum(1 for v in domain_results.values() if v['status'] == 'OK'),
        },
        'companies': company_rows if args.entity in ('companies', 'both') else [],
        'robots': robot_rows if args.entity in ('robots', 'both') else [],
    }


def render_markdown(report: dict[str, Any]) -> str:
    s = report['summary']
    lines = [
        f"# Med Machina Staleness Audit ({report['generated_on']}, tier={report['tier_filter']})",
        '',
        f"- Dataset: {s['total_companies']} companies, {s['total_robots']} robots",
        f"- Matched: {s['matched_companies']} companies, {s['matched_robots']} robots",
    ]
    if any(s[k] for k in ('domain_dead', 'domain_redirect', 'domain_waf_blocked', 'domain_ok')):
        lines.append(
            f"- Domain check: {s['domain_ok']} OK, {s['domain_redirect']} REDIRECT, "
            f"{s['domain_dead']} DEAD, {s['domain_waf_blocked']} WAF_BLOCKED"
        )

    if report['companies']:
        lines.extend([
            '',
            f"## Companies ({len(report['companies'])})",
            '',
            '| ID | Name | Status | Last Checked | Domain | Reasons | URL |',
            '|---|---|---|---|---|---|---|',
        ])
        for c in report['companies']:
            dom = c['domain_status']
            if c['http_code'] and dom != 'NOT_CHECKED':
                dom = f"{dom} ({c['http_code']})"
            if c['domain_status'] == 'REDIRECT' and c['effective_url']:
                url_cell = f"{c['url']} -> {c['effective_url']}"
            else:
                url_cell = c['url']
            lines.append(
                f"| `{c['id']}` | {c['name']} | {c['status']} | "
                f"{c['last_checked']} ({c['days_stale']}d) | {dom} | "
                f"{', '.join(c['reasons'])} | {url_cell} |"
            )

    if report['robots']:
        lines.extend([
            '',
            f"## Robots ({len(report['robots'])})",
            '',
            '| ID | Name | Lifecycle | Reg | Inst | Last Checked | Reasons |',
            '|---|---|---|---|---|---|---|',
        ])
        for r in report['robots']:
            lines.append(
                f"| `{r['id']}` | {r['name']} | {r['lifecycle']} | "
                f"{r['regulatory_count']} | {r['installations_count']} | "
                f"{r['last_checked']} ({r['days_stale']}d) | {', '.join(r['reasons'])} |"
            )

    return '\n'.join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description='Audit Med Machina robots and companies for staleness and dead/redirecting domains.')
    parser.add_argument('--tier', choices=['1', '2', '3', 'all'], default='1', help='Tier to display (default: 1)')
    parser.add_argument('--entity', choices=['robots', 'companies', 'both'], default='both', help='Entities to audit (default: both)')
    parser.add_argument('--check-domains', action='store_true', help='Run concurrent curl checks on active company homepages')
    parser.add_argument('--older-than-days', type=int, default=0, help='Filter to items checked >= N days ago')
    parser.add_argument('--limit', type=int, default=0, help='Max rows per section (0 = unlimited)')
    parser.add_argument('--format', choices=['markdown', 'json'], default='markdown', help='Output format (default: markdown)')
    parser.add_argument('--mark-checked', nargs='+', metavar='TARGET', help='Stamp targets as checked today (e.g. robot:foo company:bar)')
    parser.add_argument('--note', type=str, default=None, help='Optional note stored with --mark-checked')
    args = parser.parse_args()

    if args.mark_checked:
        return cmd_mark_checked(args.mark_checked, args.note)

    report = build_report(args)
    if args.format == 'json':
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(render_markdown(report))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
