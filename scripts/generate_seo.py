#!/usr/bin/env python3
import glob
import html
import json
import os
import re
import subprocess
from urllib.parse import quote, unquote
from datetime import datetime

BASE_URL = "https://medmachina.github.io"
PUBLIC_DIR = os.path.join(os.path.dirname(__file__), "..", "public")
DIST_DIR = os.path.join(os.path.dirname(__file__), "..", "dist")

def load_json(filename):
    filepath = os.path.join(PUBLIC_DIR, filename)
    if os.path.exists(filepath):
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def generate_robots_txt():
    content = f"""User-agent: *
Allow: /

Sitemap: {BASE_URL}/sitemap.xml
"""
    robots_path = os.path.join(PUBLIC_DIR, "robots.txt")
    with open(robots_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Generated {robots_path}")

    if os.path.exists(DIST_DIR):
        dist_robots = os.path.join(DIST_DIR, "robots.txt")
        with open(dist_robots, "w", encoding="utf-8") as f:
            f.write(content)

def get_file_lastmod(filepath, fallback_date=None):
    today = datetime.now().strftime("%Y-%m-%d")
    if not filepath or not os.path.exists(filepath):
        return fallback_date or today
    
    try:
        status_res = subprocess.run(["git", "status", "--porcelain", filepath], capture_output=True, text=True, check=False)
        if status_res.stdout.strip():
            return today
        
        git_res = subprocess.run(["git", "log", "-1", "--format=%cd", "--date=short", "--", filepath], capture_output=True, text=True, check=False)
        last_commit = git_res.stdout.strip()
        if last_commit:
            return last_commit
    except Exception:
        pass

    try:
        mtime = os.path.getmtime(filepath)
        return datetime.fromtimestamp(mtime).strftime("%Y-%m-%d")
    except Exception:
        return fallback_date or today

def generate_sitemap(robots_data, companies_data, oem_data):
    today = datetime.now().strftime("%Y-%m-%d")

    robots_dir = os.path.join(PUBLIC_DIR, "robots")
    companies_dir = os.path.join(PUBLIC_DIR, "companies")
    oem_dir = os.path.join(PUBLIC_DIR, "oem")

    urls = []

    robot_lastmods = []
    for robot in robots_data:
        if "id" in robot:
            r_id = robot["id"]
            file_path = os.path.join(robots_dir, f"{r_id}.json")
            lm = get_file_lastmod(file_path, fallback_date=robot.get("db_added"))
            robot_lastmods.append(lm)
            urls.append({
                "loc": f"{BASE_URL}/robot/{r_id}",
                "lastmod": lm,
                "priority": "0.9",
                "changefreq": "weekly"
            })

    oem_lastmods = []
    for oem in oem_data:
        if "id" in oem:
            o_id = oem["id"]
            file_path = os.path.join(oem_dir, f"{o_id}.json")
            lm = get_file_lastmod(file_path, fallback_date=oem.get("db_added"))
            oem_lastmods.append(lm)
            urls.append({
                "loc": f"{BASE_URL}/oem/{o_id}",
                "lastmod": lm,
                "priority": "0.7",
                "changefreq": "monthly"
            })

    company_lastmods = []
    for company in companies_data:
        if "name" in company:
            c_name = company["name"]
            encoded_name = quote(c_name)
            # Find matching file in public/companies/
            comp_files = glob.glob(os.path.join(companies_dir, "*.json"))
            matching_file = None
            for cf in comp_files:
                try:
                    with open(cf, "r", encoding="utf-8") as f:
                        cdata = json.load(f)
                        if cdata.get("name") == c_name:
                            matching_file = cf
                            break
                except Exception:
                    pass
            lm = get_file_lastmod(matching_file)
            company_lastmods.append(lm)
            urls.append({
                "loc": f"{BASE_URL}/company/{encoded_name}",
                "lastmod": lm,
                "priority": "0.8",
                "changefreq": "weekly"
            })

    latest_robot_mod = max(robot_lastmods) if robot_lastmods else today
    latest_company_mod = max(company_lastmods) if company_lastmods else today
    latest_oem_mod = max(oem_lastmods) if oem_lastmods else today
    latest_overall_mod = max(latest_robot_mod, latest_company_mod, latest_oem_mod)

    contribute_src = os.path.join(os.path.dirname(__file__), "..", "src", "components", "HowToContribute.vue")
    links_src = os.path.join(os.path.dirname(__file__), "..", "src", "components", "Links.vue")
    pubs_src = os.path.join(os.path.dirname(__file__), "..", "public", "publications.json")

    static_urls = [
        {"loc": f"{BASE_URL}/", "lastmod": latest_overall_mod, "priority": "1.0", "changefreq": "daily"},
        {"loc": f"{BASE_URL}/companies", "lastmod": latest_company_mod, "priority": "0.8", "changefreq": "weekly"},
        {"loc": f"{BASE_URL}/map", "lastmod": latest_overall_mod, "priority": "0.8", "changefreq": "weekly"},
        {"loc": f"{BASE_URL}/updates", "lastmod": latest_overall_mod, "priority": "0.8", "changefreq": "daily"},
        {"loc": f"{BASE_URL}/resources", "lastmod": latest_overall_mod, "priority": "0.7", "changefreq": "weekly"},
        {"loc": f"{BASE_URL}/oem", "lastmod": latest_oem_mod, "priority": "0.7", "changefreq": "weekly"},
        {"loc": f"{BASE_URL}/publications", "lastmod": get_file_lastmod(pubs_src), "priority": "0.8", "changefreq": "weekly"},
        {"loc": f"{BASE_URL}/contribute", "lastmod": get_file_lastmod(contribute_src), "priority": "0.5", "changefreq": "monthly"},
        {"loc": f"{BASE_URL}/links", "lastmod": get_file_lastmod(links_src), "priority": "0.5", "changefreq": "monthly"},
    ]

    all_urls = static_urls + urls

    xml_entries = []
    for u in all_urls:
        escaped_loc = html.escape(u['loc'], quote=True)
        xml_entries.append(f"""  <url>
    <loc>{escaped_loc}</loc>
    <lastmod>{u['lastmod']}</lastmod>
    <changefreq>{u['changefreq']}</changefreq>
    <priority>{u['priority']}</priority>
  </url>""")

    entries_str = "\n".join(xml_entries)
    sitemap_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{entries_str}
</urlset>
"""
    sitemap_path = os.path.join(PUBLIC_DIR, "sitemap.xml")
    with open(sitemap_path, "w", encoding="utf-8") as f:
        f.write(sitemap_content)
    print(f"Generated {sitemap_path} ({len(all_urls)} URLs)")

    if os.path.exists(DIST_DIR):
        dist_sitemap = os.path.join(DIST_DIR, "sitemap.xml")
        with open(dist_sitemap, "w", encoding="utf-8") as f:
            f.write(sitemap_content)

def build_prerender_html(template, title, description, canonical_url, image_url, json_ld, prerender_body):
    escaped_title = html.escape(title)
    escaped_description = html.escape(description, quote=True)
    escaped_canonical_url = html.escape(canonical_url, quote=True)

    html_out = template

    # Replace <title>
    html_out = re.sub(r'<title>.*?</title>', lambda m: f'<title>{escaped_title}</title>', html_out)

    # Replace or add meta description
    if '<meta name="description"' in html_out:
        html_out = re.sub(r'<meta name="description"[^>]*>', lambda m: f'<meta name="description" content="{escaped_description}" />', html_out)
    else:
        html_out = html_out.replace('</head>', f'  <meta name="description" content="{escaped_description}" />\n  </head>')

    # Replace or add canonical
    if '<link rel="canonical"' in html_out:
        html_out = re.sub(r'<link rel="canonical"[^>]*>', lambda m: f'<link rel="canonical" href="{escaped_canonical_url}" />', html_out)
    else:
        html_out = html_out.replace('</head>', f'  <link rel="canonical" href="{escaped_canonical_url}" />\n  </head>')

    # Open Graph & Twitter Card replacement
    html_out = re.sub(r'<meta property="og:title"[^>]*>', lambda m: f'<meta property="og:title" content="{escaped_title}" />', html_out)
    html_out = re.sub(r'<meta property="og:description"[^>]*>', lambda m: f'<meta property="og:description" content="{escaped_description}" />', html_out)
    html_out = re.sub(r'<meta property="og:url"[^>]*>', lambda m: f'<meta property="og:url" content="{escaped_canonical_url}" />', html_out)
    html_out = re.sub(r'<meta name="twitter:title"[^>]*>', lambda m: f'<meta name="twitter:title" content="{escaped_title}" />', html_out)
    html_out = re.sub(r'<meta name="twitter:description"[^>]*>', lambda m: f'<meta name="twitter:description" content="{escaped_description}" />', html_out)
    if image_url:
        full_image = image_url if image_url.startswith('http') else f"{BASE_URL}{image_url}"
        escaped_image_url = html.escape(full_image, quote=True)
        html_out = re.sub(r'<meta property="og:image"[^>]*>', lambda m: f'<meta property="og:image" content="{escaped_image_url}" />', html_out)
        html_out = re.sub(r'<meta name="twitter:image"[^>]*>', lambda m: f'<meta name="twitter:image" content="{escaped_image_url}" />', html_out)
        if image_url != "/og/og-home.png":
            html_out = re.sub(r'\s*<meta property="og:image:(width|height)"[^>]*>', '', html_out)

    # JSON-LD injection
    if json_ld:
        json_str = json.dumps(json_ld, indent=2)
        script_tag = f'<script type="application/ld+json" id="seo-jsonld">\n{json_str}\n</script>'
        if '<script type="application/ld+json"' in html_out:
            html_out = re.sub(r'<script type="application/ld\+json"[^>]*>.*?</script>', lambda m: script_tag, html_out, flags=re.DOTALL)
        else:
            html_out = html_out.replace('</head>', f'  {script_tag}\n  </head>')

    # Ingest pre-rendered HTML into <div id="app"></div>
    if prerender_body:
        html_out = html_out.replace('<div id="app"></div>', f'<div id="app">{prerender_body}</div>')

    return html_out

def prerender_dist(robots_data, companies_data, oem_data):
    index_path = os.path.join(DIST_DIR, "index.html")
    if not os.path.exists(index_path):
        print(f"Skipping prerender: {index_path} not found.")
        return

    with open(index_path, "r", encoding="utf-8") as f:
        template = f.read()

    # Pre-render robots pages
    robot_company_map = {}
    for company in companies_data:
        c_name = company.get("name", "")
        for r_id in company.get("robots", []):
            robot_company_map[r_id] = c_name

    for robot in robots_data:
        r_id = robot.get("id")
        if not r_id:
            continue
        
        name = robot.get("name", r_id)
        comp_name = robot_company_map.get(r_id, "")
        title = f"{name}{' by ' + comp_name if comp_name else ''} - Medical Robot | Med Machina"
        intro_yr = robot.get("introduction_year", "N/A")
        description = f"Specifications, regulatory history, videos, and manufacturer details for {name}{' (' + comp_name + ')' if comp_name else ''} (introduced {intro_yr})."
        canonical_url = f"{BASE_URL}/robot/{r_id}"
        
        photos = robot.get("photos", [])
        compatible_photos = [
            p["url"] for p in (photos if isinstance(photos, list) else [])
            if isinstance(p, dict) and p.get("url") and not re.search(r'\.(webp|avif|svg)(\?|$)', p["url"], re.IGNORECASE)
        ]
        image_url = compatible_photos[0] if compatible_photos else "/og/og-home.png"

        json_ld = {
            "@context": "https://schema.org",
            "@type": "MedicalDevice",
            "name": name,
            "description": description,
            "url": canonical_url,
            "image": image_url if image_url.startswith("http") else f"{BASE_URL}{image_url}"
        }
        if comp_name:
            json_ld["manufacturer"] = {
                "@type": "Organization",
                "name": comp_name
            }

        lifecycle = robot.get("lifecycle")
        lifecycle_html = f"    <li><strong>Status:</strong> {lifecycle.get('status').title()} ({lifecycle.get('year', '')}) - {html.escape(lifecycle.get('note', ''))}</li>\n" if lifecycle else ""

        body_html = f"""
<div class="container py-4">
  <h1>{name}</h1>
  <p class="lead">{description}</p>
  <ul>
    <li><strong>Manufacturer:</strong> {comp_name or 'N/A'}</li>
    <li><strong>Introduction Year:</strong> {intro_yr}</li>
{lifecycle_html}    <li><strong>Category/Tags:</strong> {', '.join(robot.get('tags', []))}</li>
  </ul>
</div>
"""
        rendered = build_prerender_html(template, title, description, canonical_url, image_url, json_ld, body_html)
        target_dir = os.path.join(DIST_DIR, "robot", r_id)
        os.makedirs(target_dir, exist_ok=True)
        with open(os.path.join(target_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(rendered)

    print(f"Pre-rendered {len(robots_data)} robot detail pages in dist/robot/")

    # Pre-render companies pages
    for company in companies_data:
        name = company.get("name")
        if not name:
            continue
        
        encoded_name = quote(name)
        title = f"{name} - Medical Robotics Company | Med Machina"
        desc_text = company.get("description", "")
        description = f"{desc_text}. Explore surgical robotics portfolio and regulatory approvals for {name}." if desc_text else f"Explore surgical robotics portfolio and company information for {name}."
        canonical_url = f"{BASE_URL}/company/{encoded_name}"
        
        same_as = []
        if company.get("linkedin_url"):
            same_as.append(company["linkedin_url"])
        if company.get("opencorporates_url"):
            same_as.append(company["opencorporates_url"])
        if company.get("urls") and len(company["urls"]) > 0:
            same_as.append(company["urls"][0].get("url"))

        json_ld = {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": name,
            "description": description,
            "url": canonical_url,
            "sameAs": [s for s in same_as if s]
        }
        if company.get("country"):
            json_ld["address"] = {"@type": "PostalAddress", "addressCountry": company["country"]}

        c_status = company.get("status")
        c_status_html = f"    <li><strong>Status:</strong> {c_status.get('state').title()} ({c_status.get('year', '')}) - {html.escape(c_status.get('note', ''))}</li>\n" if c_status else ""

        body_html = f"""
<div class="container py-4">
  <h1>{name}</h1>
  <p class="lead">{description}</p>
  <ul>
    <li><strong>Country:</strong> {company.get('country', 'N/A')}</li>
{c_status_html}    <li><strong>Robots Portfolio:</strong> {', '.join(company.get('robots', []))}</li>
  </ul>
</div>
"""
        rendered = build_prerender_html(template, title, description, canonical_url, "/og/og-home.png", json_ld, body_html)
        target_dir = os.path.join(DIST_DIR, "company", name)
        os.makedirs(target_dir, exist_ok=True)
        with open(os.path.join(target_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(rendered)

    print(f"Pre-rendered {len(companies_data)} company detail pages in dist/company/")

    # Pre-render OEM subsystem pages
    companies_by_id = {c.get("id"): c for c in companies_data if c.get("id")}
    for oem in oem_data:
        o_id = oem.get("id")
        if not o_id:
            continue
        name = oem.get("name", o_id)
        sup_name = (companies_by_id.get(oem.get("company_id")) or {}).get("name", "")
        title = f"{name}{' by ' + sup_name if sup_name else ''} - OEM Subsystem | Med Machina"
        desc_text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', oem.get("description", ""))
        description = desc_text or f"OEM {oem.get('subsystem_type', 'subsystem')} supplied by {sup_name}."
        canonical_url = f"{BASE_URL}/oem/{o_id}"
        photos = oem.get("photos", [])
        image_url = photos[0].get("url") if photos and isinstance(photos[0], dict) else "/og/og-home.png"
        body_html = f"""
<div class="container py-4">
  <h1>{html.escape(name)}</h1>
  <p class="lead">{html.escape(description)}</p>
  <ul>
    <li><strong>Supplier:</strong> {html.escape(sup_name or 'N/A')}</li>
    <li><strong>Subsystem Type:</strong> {html.escape(oem.get('subsystem_type', 'N/A'))}</li>
  </ul>
</div>
"""
        rendered = build_prerender_html(template, title, description, canonical_url, image_url, None, body_html)
        target_dir = os.path.join(DIST_DIR, "oem", o_id)
        os.makedirs(target_dir, exist_ok=True)
        with open(os.path.join(target_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(rendered)

    print(f"Pre-rendered {len(oem_data)} OEM subsystem pages in dist/oem/")

    # Pre-render static sub-routes
    static_routes = [
        {
            "path": "resources",
            "title": "Resources | Med Machina",
            "description": "OEM subsystems, curated medical robotics publications, external registries and links, contribution guidelines, and site disclaimer.",
            "body": "<div class='container py-4'><h1>Resources</h1><p>Explore OEM subsystems, curated medical robotics publications, external links, contribution guidelines, and disclaimer.</p></div>"
        },
        {
            "path": "oem",
            "title": "OEM Subsystems & Supply Chain | Med Machina",
            "description": "Robotic arms, haptic master interfaces, optical and electromagnetic trackers, and visualization modules supplied by OEMs to surgical robotics manufacturers.",
            "body": "<div class='container py-4'><h1>OEM Subsystems</h1><p>Non-clinical robotic arms, haptic masters, optical and electromagnetic trackers, and 3D optics modules supplied to surgical robot manufacturers.</p></div>"
        },
        {
            "path": "companies",
            "title": "Medical Robotics Companies | Med Machina",
            "description": "Browse companies manufacturing medical and surgical robotics systems worldwide.",
            "body": "<div class='container py-4'><h1>Medical Robotics Companies</h1><p>Browse global medical and surgical robotics manufacturers.</p></div>"
        },
        {
            "path": "map",
            "title": "Global Surgical Robotics Map | Med Machina",
            "description": "Interactive world map of surgical robotics companies, ecosystem relationships, and regulatory market access over time.",
            "body": "<div class='container py-4'><h1>Global Surgical Robotics Map</h1><p>Interactive world map of surgical robotics companies, ecosystem links, and regulatory market clearances over time.</p></div>"
        },
        {
            "path": "updates",
            "title": "Updates & Recently Added | Med Machina",
            "description": "Chronological feed of newly added medical robots, surgical robotics companies, regulatory updates, and site features on Med Machina.",
            "body": "<div class='container py-4'><h1>Updates</h1><p>Chronological log of newly added surgical robots, company profiles, regulatory updates, and site features.</p></div>"
        },
        {
            "path": "publications",
            "title": "Medical Robotics Publications & Literature | Med Machina",
            "description": "Curated landmark research papers, clinical trials, and survey articles covering the field of medical and surgical robotics.",
            "body": "<div class='container py-4'><h1>Medical Robotics Publications</h1><p>Curated landmark literature in medical and surgical robotics.</p></div>"
        },
        {
            "path": "contribute",
            "title": "How to Contribute | Med Machina",
            "description": "Learn how to contribute data, submit pull requests, or request updates for the Med Machina surgical robotics directory.",
            "body": "<div class='container py-4'><h1>How to Contribute</h1><p>Guidelines for contributing surgical robot and company dataset entries to Med Machina via GitHub Pull Requests or Issues.</p></div>"
        },
        {
            "path": "links",
            "title": "Medical Robotics Links & Resources | Med Machina",
            "description": "Curated links and resources for medical robotics, regulatory databases, and industry news.",
            "body": "<div class='container py-4'><h1>Medical Robotics Resources</h1><p>Curated links and database resources.</p></div>"
        }
    ]

    for s_route in static_routes:
        canonical_url = f"{BASE_URL}/{s_route['path']}"
        rendered = build_prerender_html(template, s_route['title'], s_route['description'], canonical_url, "/og/og-home.png", None, s_route['body'])
        target_dir = os.path.join(DIST_DIR, s_route['path'])
        os.makedirs(target_dir, exist_ok=True)
        with open(os.path.join(target_dir, "index.html"), "w", encoding="utf-8") as f:
            f.write(rendered)

    print("Pre-rendered static sub-routes in dist/")

def main():
    robots_data = load_json("robots.json")
    companies_data = load_json("companies.json")
    oem_data = load_json("oem.json")

    generate_robots_txt()
    generate_sitemap(robots_data, companies_data, oem_data)
    
    if os.path.exists(DIST_DIR):
        prerender_dist(robots_data, companies_data, oem_data)

if __name__ == "__main__":
    main()
