#!/usr/bin/env python3
"""
discover_installations.py

Discovers verified first-known country installations for clinical & research surgical
robots in Med Machina using the free, unlimited Europe PMC REST API (PubMed/MEDLINE
`SRC:MED` peer-reviewed literature) with strict single-country clinical affiliation
parsing.

Safeguards against false positives:
- Excludes reviews, systematic reviews, meta-analyses, editorials, letters, comments
  both via PubMed `PUB_TYPE` filtering and title/abstract checks.
- Per-robot unambiguous query (`TITLE` or `ABSTRACT`) + exact regex match.
- Strictly single-country authorship: all parsed author affiliations belong to one
  country, with >=50% of authors and either first or senior author explicitly matched.
- Rejects papers naming a competing surgical robot in the title, or multi-platform
  comparison abstracts (unless the target system appears in the title).
- Strictly enforces `pubYear >= robot.introduction_year` (and <= current year).
- Non-destructive merge: keeps the earliest known year per `(robot, country_code)`,
  always preserving earlier curated press releases.

Usage:
    python3 scripts/discover_installations.py --robot intuitive_da_vinci_Xi --verbose
    python3 scripts/discover_installations.py --all --write
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
import json
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

REPO_ROOT = Path(__file__).resolve().parent.parent
ROBOTS_DIR = REPO_ROOT / 'public' / 'robots'
COMPANIES_DIR = REPO_ROOT / 'public' / 'companies'

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_robots import ISO_ALPHA2_CODES, validate_installations

HEADERS = {
    'User-Agent': 'MedMachina/1.0 (https://medmachina.github.io)'
}

BAD_TITLE_RE = re.compile(
    r'\b(review|meta-analysis|meta analysis|systematic|narrative|scoping|bibliometric|'
    r'overview|landscape|emerging|current status|future of|editorial|commentary|comment on|'
    r'letter to|reply to|response to|erratum|corrigendum|retraction|survey of|state of the art|'
    r'new robotic platforms|novel robotic platforms|next-generation robotic|competing robotic|'
    r'global trends|patent|cost-effectiveness|economic evaluation|benchmark scores|'
    r'market analysis|business model|history of robotic|evolution of robotic|update on robotic|'
    r'maude|adverse event reports?|post-?market safety|pharmacovigilance|disproportionality|'
    r'fda database|device malfunction reports?)\b',
    re.I,
)

BAD_ABS_RE = re.compile(
    r'\b(systematic review|narrative review|scoping review|literature review|meta-analysis|'
    r'pubmed|embase|cochrane|scopus|web of science|prisma|bibliometric|comprehensive review|'
    r'this review|we reviewed|present review|current review|review of the literature|'
    r'pooled analysis|network meta|meta-regression|databases were searched|electronic databases|'
    r'search strategy|we searched|maude|manufacturer and user facility device experience|'
    r'fda adverse event|post-?market safety|disproportionality analysis|faers|publicly available database)\b',
    re.I,
)

CLINICAL_RE = re.compile(
    r'\b(patients?|underwent|performed|consecutive|retrospective|prospective|single-center|'
    r'single center|single-centre|our institution|our hospital|our center|our centre|'
    r'our initial experience|initial experience|early experience|first \d+|case report|'
    r'we report|we present|operating time|console time|docking time|blood loss|'
    r'hospital stay|length of stay|postoperative|intraoperative|complications?|'
    r'prostatectomy|hysterectomy|nephrectomy|colectomy|resection|arthroplasty|'
    r'lobectomy|thymectomy|cholecystectomy|hernia|anastomosis|bronchoscopy|biopsy|'
    r'radiosurgery|stereotactic|pedicle screw|catheter|ablation|angioplasty|'
    r'dental implant|phlebotomy|venipuncture|thrombectomy|neurosurgery|seeg|dbs|'
    r'cadaver|preclinical|phantom|experimental|irradiation|treated with|outcomes)\b',
    re.I,
)

ALL_PLATFORMS = {
    'davinci': re.compile(r'\bda\s*vinci\b', re.I),
    'versius': re.compile(r'\bversius\b', re.I),
    'hugo': re.compile(r'\bhugo\s*(ras|™|\(tm\)|robot)', re.I),
    'hinotori': re.compile(r'\bhinotori\b', re.I),
    'toumai': re.compile(r'\btoumai\b', re.I),
    'senhance': re.compile(r'\bsenhance\b', re.I),
    'revoi': re.compile(r'\brevo-?i\b', re.I),
    'kangduo': re.compile(r'\bkangduo\b', re.I),
    'shurui': re.compile(r'\bshurui\b', re.I),
    'mantra': re.compile(r'\bssi\s*mantra\b', re.I),
    'dexter': re.compile(r'\bdexter\b', re.I),
    'symani': re.compile(r'\bsymani\b', re.I),
    'avatera': re.compile(r'\bavatera\b', re.I),
    'mako': re.compile(r'\bmako\b', re.I),
    'rosa': re.compile(r'\brosa\b', re.I),
    'excelsius': re.compile(r'\bexcelsius\s*gps\b', re.I),
    'mazor': re.compile(r'\bmazor\b', re.I),
    'velys': re.compile(r'\bvelys\b', re.I),
    'cyberknife': re.compile(r'\bcyberknife\b', re.I),
    'corpath': re.compile(r'\bcorpath\b', re.I),
    'monarch': re.compile(r'\bmonarch\b', re.I),
    'ion': re.compile(r'\bion\s+(endoluminal|robotic|bronchoscopy)\b', re.I),
    'neuromate': re.compile(r'\bneuromate\b', re.I),
    'robodoc': re.compile(r'\brobodoc\b', re.I),
    'zeus': re.compile(r'\bzeus\b', re.I),
    'niobe': re.compile(r'\bniobe\b', re.I),
    'genesis': re.compile(r'\bstereotaxis\s+genesis\b', re.I),
    'yomi': re.compile(r'\byomi\b', re.I),
    'dvrk': re.compile(r'\b(dvrk|da\s*vinci\s*research\s*kit)\b', re.I),
    'raven': re.compile(r'\braven[- ]?(ii|2)\b', re.I),
    'sarrp': re.compile(r'\bsarrp\b', re.I),
}

# Ordered (most-specific first!) regex patterns to match the country at the tail of a PubMed affiliation string
COUNTRY_PATTERNS = [
    # Special territories / disambiguated multi-word regions first
    ('HK', r'\bhong\s+kong\b'),
    ('MO', r'\b(macao|macau)\b'),
    ('TW', r'\b(taiwan|r\.?o\.?c\.?)\b'),
    ('PR', r'\bpuerto\s+rico\b'),
    ('US', r'\b(united\s+states(?:\s+of\s+america)?|u\.?s\.?a\.?|new\s+mexico|new\s+jersey|new\s+york|new\s+hampshire|north\s+carolina|south\s+carolina|north\s+dakota|south\s+dakota|west\s+virginia|rhode\s+island|california|texas|florida|pennsylvania|illinois|ohio|michigan|massachusetts|minnesota|maryland|virginia|washington,?\s*d\.?c\.?|indiana|wisconsin|missouri|tennessee|colorado|arizona|connecticut|oregon|iowa|utah|nevada|kansas|kentucky|louisiana|alabama|oklahoma|nebraska|arkansas|mississippi|vermont|maine|montana|idaho|wyoming|alaska|hawaii|delaware)\b'),
    ('GB', r'\b(united\s+kingdom|u\.?k\.?|england|scotland|wales|northern\s+ireland|great\s+britain)\b'),
    ('AU', r'\b(australia|new\s+south\s+wales|victoria,?\s*australia|queensland)\b'),
    ('CA', r'\b(canada|ontario|quebec|québec|british\s+columbia|alberta|manitoba|nova\s+scotia|saskatchewan)\b'),
    ('KR', r'\b(south\s+korea|republic\s+of\s+korea|korea)\b'),
    ('CN', r'\b(people\'?s\s+republic\s+of\s+china|p\.?r\.?\s*china|china)\b'),
    ('JP', r'\bjapan\b'),
    ('DE', r'\b(germany|deutschland)\b'),
    ('FR', r'\bfrance\b'),
    ('IT', r'\b(italy|italia)\b'),
    ('ES', r'\b(spain|españa|espana)\b'),
    ('NL', r'\b(the\s+netherlands|netherlands|nederland)\b'),
    ('BE', r'\b(belgium|belgique|belgië|belgie)\b'),
    ('CH', r'\b(switzerland|schweiz|suisse|svizzera)\b'),
    ('AT', r'\b(austria|österreich|osterreich)\b'),
    ('SE', r'\b(sweden|sverige)\b'),
    ('NO', r'\b(norway|norge)\b'),
    ('DK', r'\b(denmark|danmark)\b'),
    ('FI', r'\b(finland|suomi)\b'),
    ('IE', r'\b(ireland|eire)\b'),
    ('PT', r'\bportugal\b'),
    ('PL', r'\b(poland|polska)\b'),
    ('CZ', r'\b(czech\s+republic|czechia|česká\s+republika)\b'),
    ('SK', r'\b(slovakia|slovak\s+republic)\b'),
    ('HU', r'\b(hungary|magyarország)\b'),
    ('RO', r'\bromania\b'),
    ('BG', r'\bbulgaria\b'),
    ('GR', r'\b(greece|hellas)\b'),
    ('HR', r'\b(croatia|hrvatska)\b'),
    ('SI', r'\b(slovenia|slovenija)\b'),
    ('RS', r'\bserbia\b'),
    ('LT', r'\b(lithuania|lietuva)\b'),
    ('LV', r'\blatvia\b'),
    ('EE', r'\bestonia\b'),
    ('LU', r'\bluxembourg\b'),
    ('CY', r'\bcyprus\b'),
    ('MT', r'\bmalta\b'),
    ('IS', r'\biceland\b'),
    ('UA', r'\bukraine\b'),
    ('BY', r'\bbelarus\b'),
    ('RU', r'\b(russian\s+federation|russia)\b'),
    ('TR', r'\b(türkiye|turkiye|turkey)\b'),
    ('IL', r'\bisrael\b'),
    ('SA', r'\bsaudi\s+arabia\b'),
    ('AE', r'\b(united\s+arab\s+emirates|u\.?a\.?e\.?|dubai|abu\s+dhabi)\b'),
    ('QA', r'\bqatar\b'),
    ('KW', r'\bkuwait\b'),
    ('BH', r'\bbahrain\b'),
    ('OM', r'\boman\b'),
    ('JO', r'\bjordan\b'),
    ('LB', r'\blebanon\b'),
    ('EG', r'\begypt\b'),
    ('MA', r'\bmorocco\b'),
    ('TN', r'\btunisia\b'),
    ('DZ', r'\balgeria\b'),
    ('ZA', r'\bsouth\s+africa\b'),
    ('NG', r'\bnigeria\b'),
    ('KE', r'\bkenya\b'),
    ('IR', r'\biran\b'),
    ('IQ', r'\biraq\b'),
    ('IN', r'\bindia\b'),
    ('PK', r'\bpakistan\b'),
    ('BD', r'\bbangladesh\b'),
    ('LK', r'\bsri\s+lanka\b'),
    ('NP', r'\bnepal\b'),
    ('SG', r'\bsingapore\b'),
    ('MY', r'\bmalaysia\b'),
    ('TH', r'\bthailand\b'),
    ('VN', r'\b(vietnam|viet\s+nam)\b'),
    ('ID', r'\bindonesia\b'),
    ('PH', r'\bphilippines\b'),
    ('NZ', r'\bnew\s+zealand\b'),
    ('MX', r'\b(mexico|méxico)\b'),
    ('BR', r'\b(brazil|brasil)\b'),
    ('AR', r'\bargentina\b'),
    ('CL', r'\bchile\b'),
    ('CO', r'\bcolombia\b'),
    ('PE', r'\bperu\b'),
    ('EC', r'\becuador\b'),
    ('PA', r'\bpanama\b'),
    ('UY', r'\buruguay\b'),
    ('PY', r'\bparaguay\b'),
    ('VE', r'\bvenezuela\b'),
    ('CR', r'\bcosta\s+rica\b'),
    ('GT', r'\bguatemala\b'),
    ('DO', r'\bdominican\s+republic\b'),
    ('KZ', r'\bkazakhstan\b'),
    ('UZ', r'\buzbekistan\b'),
    ('AZ', r'\bazerbaijan\b'),
    ('AM', r'\barmenia\b'),
    ('GE', r'\btbilisi\b'),  # avoid US state Georgia false positive
]
COMPILED_COUNTRY_PATTERNS = [(cc, re.compile(pat, re.I)) for cc, pat in COUNTRY_PATTERNS]

EMAIL_TAIL_RE = re.compile(r'(?:electronic\s+address|e-?mail)\s*:.*$', re.I)
EMAIL_RE = re.compile(r'\S+@\S+')


def extract_country_from_affiliation(aff):
    """Extract ISO alpha-2 country code from the trailing location portion of an affiliation string."""
    if not aff or not isinstance(aff, str):
        return None
    cleaned = EMAIL_TAIL_RE.sub('', aff)
    cleaned = EMAIL_RE.sub('', cleaned).strip(' .,;()[]')
    if not cleaned:
        return None

    # Focus on the last 2 comma-separated segments (where country/state sits) to prevent
    # institution names like "American University of Beirut, Lebanon" from matching US.
    parts = [p.strip() for p in cleaned.split(',') if p.strip()]
    tail = ', '.join(parts[-2:]) if len(parts) >= 2 else cleaned

    # First try matching strictly on the very last segment
    last_seg = parts[-1] if parts else cleaned
    for cc, pat in COMPILED_COUNTRY_PATTERNS:
        if pat.search(last_seg):
            return cc
    # Then check the last 2 segments (handles e.g. "Hong Kong, China" or "Miami, FL 33136")
    for cc, pat in COMPILED_COUNTRY_PATTERNS:
        if pat.search(tail):
            return cc
    # Handle US 2-letter state + 5-digit ZIP pattern (e.g. "Boston, MA 02115")
    if re.search(r'\b[A-Z]{2}\s+\d{5}(?:-\d{4})?\b', tail):
        return 'US'
    return None


# Carefully curated per-robot Europe PMC (TITLE / ABSTRACT) queries
ROBOT_QUERIES = {
    'intuitive_da_vinci': {
        'query': '(TITLE:"da Vinci" OR ABSTRACT:"da Vinci") AND (TITLE:"robot" OR TITLE:"robotic" OR ABSTRACT:"robotic" OR ABSTRACT:"Intuitive")',
        'regex': r'\bda\s*vinci\b(?!\s*(?:s\b|si\b|xi\b|sp\b|x\b|5\b|research))',
        'platform': 'davinci',
        'max_year': 2007,
    },
    'intuitive_da_vinci_S': {
        'query': '(TITLE:"da Vinci S" OR ABSTRACT:"da Vinci S") AND (TITLE:"robot" OR ABSTRACT:"robot" OR ABSTRACT:"Intuitive")',
        'methods_query': 'METHODS:"da Vinci S surgical" OR METHODS:"da Vinci S system" OR METHODS:"da Vinci S robot"',
        'regex': r'\bda\s*vinci\s+s\s+(?:surgical|system|robot|platform|hd)\b',
        'platform': 'davinci',
        'max_year': 2016,
    },
    'intuitive_da_vinci_Si': {
        'query': '(TITLE:"da Vinci Si" OR ABSTRACT:"da Vinci Si")',
        'methods_query': 'METHODS:"da Vinci Si"',
        'regex': r'\bda\s*vinci\s+si\b',
        'platform': 'davinci',
    },
    'intuitive_da_vinci_Xi': {
        'query': '(TITLE:"da Vinci Xi" OR ABSTRACT:"da Vinci Xi")',
        'methods_query': 'METHODS:"da Vinci Xi"',
        'regex': r'\bda\s*vinci\s+xi\b',
        'platform': 'davinci',
    },
    'intuitive_da_vinci_X': {
        'query': '(TITLE:"da Vinci X" OR ABSTRACT:"da Vinci X") AND (ABSTRACT:"surgical" OR ABSTRACT:"robotic")',
        'methods_query': 'METHODS:"da Vinci X surgical" OR METHODS:"da Vinci X system"',
        'regex': r'\bda\s*vinci\s+x\s+(?:surgical|system|robot|platform)\b',
        'platform': 'davinci',
    },
    'intuitive_da_vinci_SP': {
        'query': '(TITLE:"da Vinci SP" OR ABSTRACT:"da Vinci SP")',
        'methods_query': 'METHODS:"da Vinci SP"',
        'regex': r'\bda\s*vinci\s+sp\b',
        'platform': 'davinci',
    },
    'intuitive_da_vinci_5': {
        'query': '(TITLE:"da Vinci 5" OR ABSTRACT:"da Vinci 5") AND (ABSTRACT:"robotic" OR ABSTRACT:"Intuitive" OR TITLE:"da Vinci 5")',
        'methods_query': 'METHODS:"da Vinci 5 surgical" OR METHODS:"da Vinci 5 system"',
        'regex': r'\bda\s*vinci\s+5\b(?!\s*(?:mm|cm|year|yr|port|arm|patient|case|degree|min))',
        'platform': 'davinci',
    },
    'intuitive_ion': {
        'query': '(TITLE:"Ion" OR ABSTRACT:"Ion") AND (ABSTRACT:"endoluminal" OR ABSTRACT:"robotic-assisted bronchoscopy" OR ABSTRACT:"robotic bronchoscopy") AND ABSTRACT:"Intuitive"',
        'methods_query': 'METHODS:"Ion endoluminal" OR (METHODS:"Ion" AND METHODS:"Intuitive" AND METHODS:"bronchoscopy")',
        'regex': r'\bion\b.{0,100}\b(endoluminal|bronchoscop|intuitive)\b|\b(endoluminal|bronchoscop|intuitive)\b.{0,100}\bion\b',
        'platform': 'ion',
    },
    'cmr_versius': {
        'query': '(TITLE:"Versius" OR ABSTRACT:"Versius") AND (ABSTRACT:"robot" OR ABSTRACT:"robotic" OR ABSTRACT:"CMR" OR TITLE:"Versius")',
        'methods_query': 'METHODS:"Versius" AND METHODS:"CMR"',
        'regex': r'\bversius\b',
        'platform': 'versius',
    },
    'medtronic_hugo_ras': {
        'query': '(TITLE:"Hugo RAS" OR ABSTRACT:"Hugo RAS" OR ((TITLE:"Hugo" OR ABSTRACT:"Hugo") AND ABSTRACT:"Medtronic" AND ABSTRACT:"robotic"))',
        'methods_query': 'METHODS:"Hugo RAS"',
        'regex': r'\bhugo(\s*™|\s*\(tm\))?\s*(ras|robot)',
        'platform': 'hugo',
    },
    'asensus_senhance': {
        'query': '(TITLE:"Senhance" OR ABSTRACT:"Senhance")',
        'methods_query': 'METHODS:"Senhance"',
        'regex': r'\bsenhance\b',
        'platform': 'senhance',
    },
    'medicaroid_hinotori': {
        'query': '(TITLE:"hinotori" OR ABSTRACT:"hinotori") AND (ABSTRACT:"robot" OR ABSTRACT:"robotic" OR ABSTRACT:"Medicaroid" OR TITLE:"hinotori")',
        'methods_query': 'METHODS:"hinotori" AND METHODS:"Medicaroid"',
        'regex': r'\bhinotori\b',
        'platform': 'hinotori',
    },
    'medbot_toumai': {
        'query': '(TITLE:"Toumai" OR ABSTRACT:"Toumai") AND (ABSTRACT:"robot" OR ABSTRACT:"robotic" OR ABSTRACT:"MicroPort" OR TITLE:"Toumai")',
        'methods_query': 'METHODS:"Toumai" AND METHODS:"MicroPort"',
        'regex': r'\btoumai\b',
        'platform': 'toumai',
    },
    'distalmotion_dexter': {
        'query': '(TITLE:"Dexter" OR ABSTRACT:"Dexter") AND (ABSTRACT:"Distalmotion" OR TITLE:"Distalmotion")',
        'methods_query': 'METHODS:"Dexter" AND METHODS:"Distalmotion"',
        'regex': r'\bdexter\b',
        'platform': 'dexter',
    },
    'ssii_mantra': {
        'query': '(TITLE:"SSI Mantra" OR ABSTRACT:"SSI Mantra" OR ABSTRACT:"SSi Mantra")',
        'methods_query': 'METHODS:"SSI Mantra" OR METHODS:"SSi Mantra"',
        'regex': r'\bssi\s*mantra\b',
        'platform': 'mantra',
    },
    'revo_revo_i': {
        'query': '(TITLE:"Revo-i" OR ABSTRACT:"Revo-i") AND (ABSTRACT:"robot" OR ABSTRACT:"robotic" OR ABSTRACT:"surgical")',
        'regex': r'\brevo-?i\b',
        'platform': 'revoi',
    },
    'sagebot_kangduo': {
        'query': '(TITLE:"KangDuo" OR ABSTRACT:"KangDuo" OR ABSTRACT:"KD-SR")',
        'regex': r'\b(kangduo|kd-sr-?\d*)\b',
        'platform': 'kangduo',
    },
    'surgerii_shurui': {
        'query': '(TITLE:"SHURUI" OR ABSTRACT:"SHURUI") AND (ABSTRACT:"robot" OR ABSTRACT:"robotic" OR ABSTRACT:"single-port")',
        'regex': r'\bshurui\b',
        'platform': 'shurui',
    },
    'edge_multi_port': {
        'query': '(ABSTRACT:"MP1000" AND (ABSTRACT:"Edge Medical" OR ABSTRACT:"robotic"))',
        'regex': r'\bmp1000\b',
        'platform': 'edge',
    },
    'edge_single_port': {
        'query': '(ABSTRACT:"SP1000" AND (ABSTRACT:"Edge Medical" OR ABSTRACT:"single-port"))',
        'regex': r'\bsp1000\b',
        'platform': 'edge',
    },
    'avatera_avatera': {
        'query': '(TITLE:"avatera" OR ABSTRACT:"avatera") AND (ABSTRACT:"robot" OR ABSTRACT:"robotic")',
        'regex': r'\bavatera\b',
        'platform': 'avatera',
    },
    'computer_motion_zeus': {
        'query': '(TITLE:"ZEUS" OR ABSTRACT:"ZEUS") AND (ABSTRACT:"Computer Motion" OR ABSTRACT:"robotic surgical" OR ABSTRACT:"telemanipulator")',
        'regex': r'\bzeus\b',
        'platform': 'zeus',
        'max_year': 2009,
    },
    'moon_maestro': {
        'query': '(ABSTRACT:"Moon Surgical" AND ABSTRACT:"Maestro")',
        'regex': r'\bmaestro\b',
        'platform': 'maestro',
    },
    'momentis_anovo': {
        'query': '((TITLE:"Anovo" OR ABSTRACT:"Anovo") AND (ABSTRACT:"Momentis" OR ABSTRACT:"transvaginal" OR ABSTRACT:"robotic")) OR (ABSTRACT:"Hominis" AND ABSTRACT:"Memic")',
        'regex': r'\b(anovo|hominis)\b',
        'platform': 'anovo',
    },
    'virtual_incision_mira': {
        'query': '(ABSTRACT:"Virtual Incision" AND ABSTRACT:"MIRA")',
        'regex': r'\bmira\b',
        'platform': 'mira',
    },
    'cornerstone_sentire': {
        'query': '(ABSTRACT:"Cornerstone Robotics" AND ABSTRACT:"Sentire")',
        'regex': r'\bsentire\b',
        'platform': 'sentire',
    },
    'riverfield_saroa': {
        'query': '(TITLE:"Saroa" OR ABSTRACT:"Saroa") AND (ABSTRACT:"Riverfield" OR ABSTRACT:"pneumatic" OR ABSTRACT:"robotic")',
        'regex': r'\bsaroa\b',
        'platform': 'saroa',
    },
    'ronovo_carina': {
        'query': '(ABSTRACT:"Ronovo" AND ABSTRACT:"Carina")',
        'regex': r'\bcarina\b',
        'platform': 'carina',
    },
    'rob_surgical_bitrack': {
        'query': '(TITLE:"Bitrack" OR ABSTRACT:"Bitrack") AND (ABSTRACT:"Rob Surgical" OR ABSTRACT:"robotic")',
        'regex': r'\bbitrack\b',
        'platform': 'bitrack',
    },
    'livsmed_artiSential': {
        'query': '(TITLE:"ArtiSential" OR ABSTRACT:"ArtiSential")',
        'regex': r'\bartisential\b',
        'platform': 'artisential',
    },
    'stryker_mako': {
        'query': '(TITLE:"Mako" OR ABSTRACT:"Mako" OR TITLE:"MAKOplasty" OR ABSTRACT:"MAKOplasty") AND (ABSTRACT:"arthroplasty" OR ABSTRACT:"Stryker" OR ABSTRACT:"knee" OR ABSTRACT:"hip") AND (ABSTRACT:"robot" OR ABSTRACT:"robotic")',
        'methods_query': 'METHODS:"Mako" AND METHODS:"Stryker" AND METHODS:"arthroplasty"',
        'regex': r'\b(mako|makoplasty)\b',
        'platform': 'mako',
    },
    'smith_nephew_cori': {
        'query': '(TITLE:"CORI" OR ABSTRACT:"CORI") AND (ABSTRACT:"arthroplasty" OR ABSTRACT:"Smith" OR ABSTRACT:"Nephew" OR ABSTRACT:"knee") AND (ABSTRACT:"robot" OR ABSTRACT:"robotic")',
        'methods_query': 'METHODS:"CORI" AND (METHODS:"Smith" OR METHODS:"Nephew") AND METHODS:"arthroplasty"',
        'regex': r'\bcori\b',
        'platform': 'cori',
    },
    'smith_nephew_navio': {
        'query': '(TITLE:"NAVIO" OR ABSTRACT:"NAVIO" OR TITLE:"NavioPFS" OR ABSTRACT:"NavioPFS") AND (ABSTRACT:"arthroplasty" OR ABSTRACT:"knee" OR ABSTRACT:"Blue Belt" OR ABSTRACT:"Smith") AND (ABSTRACT:"robot" OR ABSTRACT:"robotic")',
        'methods_query': 'METHODS:"NAVIO" AND (METHODS:"arthroplasty" OR METHODS:"knee")',
        'regex': r'\b(navio|naviopfs)\b',
        'platform': 'navio',
    },
    'yakebot_dental': {
        'query': '(TITLE:"Yakebot" OR ABSTRACT:"Yakebot" OR TITLE:"Yekebot" OR ABSTRACT:"Yekebot")',
        'methods_query': '(METHODS:"Yakebot" OR METHODS:"Yekebot")',
        'regex': r'\b(yakebot|yekebot)\b',
        'platform': 'yakebot',
    },
    'quantum_surgical_epione': {
        'query': '(TITLE:"Epione" OR ABSTRACT:"Epione") AND (ABSTRACT:"Quantum Surgical" OR ABSTRACT:"ablation" OR ABSTRACT:"percutaneous" OR ABSTRACT:"robot")',
        'methods_query': 'METHODS:"Epione" AND (METHODS:"Quantum Surgical" OR METHODS:"ablation" OR METHODS:"percutaneous")',
        'regex': r'\bepione\b',
        'platform': 'epione',
    },
    'zimmer_rosa': {
        'query': '(TITLE:"ROSA" OR ABSTRACT:"ROSA") AND (ABSTRACT:"Zimmer" OR ABSTRACT:"Medtech" OR ABSTRACT:"arthroplasty" OR ABSTRACT:"stereotactic" OR ABSTRACT:"SEEG") AND (ABSTRACT:"robot" OR ABSTRACT:"robotic")',
        'methods_query': 'METHODS:"ROSA" AND (METHODS:"Zimmer" OR METHODS:"Medtech") AND METHODS:"robot"',
        'regex': r'\brosa\b',
        'platform': 'rosa',
    },
    'globus_excelsius_gps': {
        'query': '(TITLE:"ExcelsiusGPS" OR ABSTRACT:"ExcelsiusGPS" OR TITLE:"Excelsius GPS" OR ABSTRACT:"Excelsius GPS")',
        'methods_query': 'METHODS:"ExcelsiusGPS" OR METHODS:"Excelsius GPS"',
        'regex': r'\bexcelsius\s*gps\b',
        'platform': 'excelsius',
    },
    'medtronic_mazor': {
        'query': '(TITLE:"Mazor" OR ABSTRACT:"Mazor") AND (ABSTRACT:"Medtronic" OR ABSTRACT:"Renaissance" OR ABSTRACT:"Mazor X" OR ABSTRACT:"spine" OR ABSTRACT:"pedicle")',
        'methods_query': 'METHODS:"Mazor X" OR METHODS:"Mazor Renaissance"',
        'regex': r'\bmazor\b',
        'platform': 'mazor',
    },
    'j&j_velys': {
        'query': '(TITLE:"VELYS" OR ABSTRACT:"VELYS") AND (ABSTRACT:"arthroplasty" OR ABSTRACT:"knee" OR ABSTRACT:"DePuy" OR ABSTRACT:"robotic")',
        'methods_query': 'METHODS:"VELYS" AND METHODS:"DePuy"',
        'regex': r'\bvelys\b',
        'platform': 'velys',
    },
    'iss_robodoc': {
        'query': '(TITLE:"ROBODOC" OR ABSTRACT:"ROBODOC")',
        'regex': r'\brobodoc\b',
        'platform': 'robodoc',
    },
    'renishaw_neuromate': {
        'query': '(TITLE:"Neuromate" OR ABSTRACT:"Neuromate") AND (ABSTRACT:"stereotactic" OR ABSTRACT:"robot" OR ABSTRACT:"Renishaw" OR ABSTRACT:"SEEG" OR ABSTRACT:"DBS")',
        'regex': r'\bneuromate\b',
        'platform': 'neuromate',
    },
    'curexo_cuvis_joint': {
        'query': '(TITLE:"CUVIS-joint" OR ABSTRACT:"CUVIS-joint" OR ABSTRACT:"CUVIS joint")',
        'regex': r'\bcuvis[- ]?joint\b',
        'platform': 'cuvis',
    },
    'curexo_cuvis_spine': {
        'query': '(TITLE:"CUVIS-spine" OR ABSTRACT:"CUVIS-spine" OR ABSTRACT:"CUVIS spine")',
        'regex': r'\bcuvis[- ]?spine\b',
        'platform': 'cuvis',
    },
    'medbot_skywalker': {
        'query': '((TITLE:"SkyWalker" OR ABSTRACT:"SkyWalker") AND (ABSTRACT:"MicroPort" OR ABSTRACT:"arthroplasty")) OR (ABSTRACT:"Honghu" AND ABSTRACT:"arthroplasty")',
        'regex': r'\b(skywalker|honghu)\b',
        'platform': 'skywalker',
    },
    'neocis_yomi': {
        'query': '(TITLE:"Yomi" OR ABSTRACT:"Yomi") AND (ABSTRACT:"dental" OR ABSTRACT:"Neocis" OR ABSTRACT:"implant") AND (ABSTRACT:"robot" OR ABSTRACT:"robotic")',
        'regex': r'\byomi\b',
        'platform': 'yomi',
    },
    'think_surgical_t_mini': {
        'query': '(TITLE:"TMINI" OR ABSTRACT:"TMINI") AND (ABSTRACT:"arthroplasty" OR ABSTRACT:"THINK Surgical" OR ABSTRACT:"knee")',
        'regex': r'\btmini\b',
        'platform': 'tmini',
    },
    'ecential_robotics_platform': {
        'query': '(TITLE:"eCential" OR ABSTRACT:"eCential" OR TITLE:"Surgivisio" OR ABSTRACT:"Surgivisio")',
        'regex': r'\b(ecential|surgivisio)\b',
        'platform': 'ecential',
    },
    'j&j_monarch': {
        'query': '(TITLE:"Monarch" OR ABSTRACT:"Monarch") AND (ABSTRACT:"Auris" OR ABSTRACT:"robotic bronchoscopy" OR ABSTRACT:"robotic-assisted bronchoscopy" OR ABSTRACT:"ureteroscopy")',
        'regex': r'\bmonarch\b',
        'platform': 'monarch',
    },
    'noah_galaxy': {
        'query': '(ABSTRACT:"Noah Medical" AND ABSTRACT:"Galaxy")',
        'regex': r'\bgalaxy\b',
        'platform': 'galaxy',
    },
    'endomaster_ease': {
        'query': '(TITLE:"EndoMaster" OR ABSTRACT:"EndoMaster")',
        'regex': r'\bendomaster\b',
        'platform': 'endomaster',
    },
    'mmi_symani': {
        'query': '(TITLE:"Symani" OR ABSTRACT:"Symani") AND (ABSTRACT:"microsurgery" OR ABSTRACT:"robotic" OR ABSTRACT:"MMI" OR TITLE:"Symani")',
        'methods_query': 'METHODS:"Symani" AND METHODS:"Medical Microinstruments"',
        'regex': r'\bsymani\b',
        'platform': 'symani',
    },
    'microsure_musa_3': {
        'query': '(ABSTRACT:"Microsure" AND ABSTRACT:"MUSA")',
        'regex': r'\bmusa\b',
        'platform': 'musa',
    },
    'corindus_corpath': {
        'query': '(TITLE:"CorPath" OR ABSTRACT:"CorPath")',
        'methods_query': 'METHODS:"CorPath"',
        'regex': r'\bcorpath\b',
        'platform': 'corpath',
    },
    'robocath_r_one': {
        'query': '(TITLE:"R-One" OR ABSTRACT:"R-One") AND (ABSTRACT:"Robocath" OR ABSTRACT:"coronary" OR ABSTRACT:"angioplasty" OR ABSTRACT:"PCI")',
        'regex': r'\br-one\b|\brobocath\b',
        'platform': 'robocath',
    },
    'stereotaxis_niobe': {
        'query': '(TITLE:"Niobe" OR ABSTRACT:"Niobe") AND (ABSTRACT:"Stereotaxis" OR ABSTRACT:"magnetic navigation" OR ABSTRACT:"ablation")',
        'regex': r'\bniobe\b',
        'platform': 'niobe',
    },
    'stereotaxis_genesis': {
        'query': '(ABSTRACT:"Stereotaxis" AND ABSTRACT:"Genesis")',
        'regex': r'\bgenesis\b',
        'platform': 'genesis',
    },
    'hansen_medical_sensei_x2': {
        'query': '(ABSTRACT:"Hansen Medical" AND ABSTRACT:"Sensei")',
        'regex': r'\bsensei\b',
        'platform': 'sensei',
    },
    'ln_robotics_aviar': {
        'query': '(ABSTRACT:"LN Robotics" AND ABSTRACT:"AVIAR")',
        'regex': r'\baviar\b',
        'platform': 'aviar',
    },
    'accuray_cyberknife': {
        'query': '(TITLE:"CyberKnife" OR ABSTRACT:"CyberKnife")',
        'methods_query': 'METHODS:"CyberKnife"',
        'regex': r'\bcyberknife\b',
        'platform': 'cyberknife',
    },
    'biobot_mona_lisa': {
        'query': '(TITLE:"Mona Lisa" OR ABSTRACT:"Mona Lisa") AND (ABSTRACT:"Biobot" OR ABSTRACT:"prostate biopsy" OR ABSTRACT:"iSR\'obot")',
        'regex': r'\bmona\s+lisa\b',
        'platform': 'monalisa',
    },
    'histosonics_edison': {
        'query': '(ABSTRACT:"HistoSonics" AND (ABSTRACT:"Edison" OR ABSTRACT:"histotripsy"))',
        'regex': r'\b(histosonics|edison)\b',
        'platform': 'edison',
    },
    'ins_micromate': {
        'query': '(TITLE:"Micromate" OR ABSTRACT:"Micromate" OR ABSTRACT:"iSYS1") AND (ABSTRACT:"Interventional Systems" OR ABSTRACT:"iSYS" OR ABSTRACT:"biopsy" OR ABSTRACT:"needle" OR ABSTRACT:"robot")',
        'regex': r'\b(micromate|isys1)\b',
        'platform': 'micromate',
    },
    'vitestro_aletta': {
        'query': '(TITLE:"Vitestro" OR ABSTRACT:"Vitestro")',
        'regex': r'\bvitestro\b',
        'platform': 'vitestro',
    },
    'ropca_arthur': {
        'query': '(ABSTRACT:"ROPCA" OR (ABSTRACT:"ARTHUR" AND ABSTRACT:"ultrasound" AND ABSTRACT:"rheumatoid"))',
        'regex': r'\b(ropca|arthur)\b',
        'platform': 'arthur',
    },
    'dvrk_dvrk': {
        'query': '(TITLE:"da Vinci Research Kit" OR ABSTRACT:"da Vinci Research Kit" OR TITLE:"dVRK" OR ABSTRACT:"dVRK")',
        'regex': r'\b(dvrk|da\s*vinci\s*research\s*kit)\b',
        'platform': 'dvrk',
        'default_type': 'research',
    },
    'raven_II': {
        'query': '(TITLE:"Raven-II" OR ABSTRACT:"Raven-II" OR TITLE:"Raven II" OR ABSTRACT:"Raven II") AND (ABSTRACT:"surgical" OR ABSTRACT:"robot" OR TITLE:"robot")',
        'regex': r'\braven[- ]?(ii|2)\b',
        'platform': 'raven',
        'default_type': 'research',
    },
    'xstrahl_sarrp': {
        'query': '(TITLE:"Small Animal Radiation Research Platform" OR ABSTRACT:"Small Animal Radiation Research Platform" OR ((TITLE:"SARRP" OR ABSTRACT:"SARRP") AND (ABSTRACT:"Xstrahl" OR ABSTRACT:"irradiation" OR ABSTRACT:"radiotherapy")))',
        'regex': r'\b(sarrp|small\s+animal\s+radiation\s+research\s+platform)\b',
        'platform': 'sarrp',
        'default_type': 'research',
    },
}


def epmc_get(params_dict, retries=3):
    url = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?' + urllib.parse.urlencode(params_dict)
    delay = 0.5
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=25) as resp:
                return json.loads(resp.read().decode('utf-8'))
        except Exception:
            if attempt < retries - 1:
                time.sleep(delay)
                delay *= 2
                continue
            return None
    return None


def evaluate_article(rec, cfg, exact_re, min_yr, max_yr, require_regex_in_ta=True):
    pub_year_raw = rec.get('pubYear')
    try:
        yr = int(pub_year_raw)
    except (TypeError, ValueError):
        return None
    if yr < min_yr or yr > max_yr:
        return None

    title = rec.get('title') or ''
    if BAD_TITLE_RE.search(title):
        return None

    # Exclude review/commentary pub types defensively
    pub_types = [pt.lower() for pt in ((rec.get('pubTypeList') or {}).get('pubType') or [])]
    if any(t in pub_types for t in ('review', 'systematic review', 'meta-analysis', 'editorial', 'letter', 'comment', 'published erratum')):
        return None

    authors = (rec.get('authorList') or {}).get('author') or []
    if not authors:
        return None

    author_countries = []
    all_ccs = set()
    for a in authors:
        affs = [
            d.get('affiliation', '')
            for d in ((a.get('authorAffiliationDetailsList') or {}).get('authorAffiliation') or [])
            if d.get('affiliation')
        ]
        # Fallback to single string field if present
        if not affs and a.get('affiliation'):
            affs = [a['affiliation']]
        a_ccs = set()
        for aff in affs:
            cc = extract_country_from_affiliation(aff)
            if cc and cc in ISO_ALPHA2_CODES:
                a_ccs.add(cc)
                all_ccs.add(cc)
        author_countries.append(a_ccs)

    # Strictly single-country study: all parsed author affiliations point to ONE country
    if len(all_ccs) != 1:
        return None
    cc = next(iter(all_ccs))

    # First or senior (last) author must explicitly match `cc`, and >=50% of authors must have `cc`
    # (or if PubMed only stored a single affiliation on the first author — very common pre-2014 — accept first author!)
    affiliated_count = sum(1 for s in author_countries if cc in s)
    has_first = cc in author_countries[0]
    has_last = cc in author_countries[-1]
    if not has_first and not has_last:
        return None
    if yr >= 2015 and affiliated_count * 2 < len(authors) and not (has_first and affiliated_count == 1 and all(len(s) == 0 for s in author_countries[1:])):
        return None

    self_platform = cfg.get('platform', '')
    other_in_title = any(
        k != self_platform and pat.search(title)
        for k, pat in ALL_PLATFORMS.items()
    )
    if other_in_title:
        return None

    abstract = rec.get('abstractText') or ''
    if BAD_ABS_RE.search(abstract):
        return None

    full = f"{title} {abstract}"
    if require_regex_in_ta:
        if not exact_re.search(full):
            return None
        in_title = bool(exact_re.search(title))
        matched_platforms = [k for k, pat in ALL_PLATFORMS.items() if pat.search(full)]
        if len(matched_platforms) >= 3:
            return None
        if not in_title and len(matched_platforms) > 1:
            return None
    else:
        # Methods-section hit: still ensure abstract isn't a multi-platform comparison of other robots
        matched_platforms = [k for k, pat in ALL_PLATFORMS.items() if k != self_platform and pat.search(full)]
        if len(matched_platforms) >= 2:
            return None

    if cfg.get('default_type') != 'research' and not CLINICAL_RE.search(full):
        return None

    pmid = rec.get('pmid')
    doi = rec.get('doi')
    if pmid:
        link = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
    elif doi:
        link = f"https://doi.org/{doi}"
    else:
        return None

    return {
        'country_code': cc,
        'year': yr,
        'url': link,
        'type': cfg.get('default_type', 'commercial'),
        '_title': title,
    }


def _scan_epmc_query(q, cfg, exact_re, intro, max_yr, earliest, max_pages, require_regex_in_ta):
    cursor = '*'
    for _ in range(max_pages):
        data = epmc_get({
            'query': q,
            'format': 'json',
            'resultType': 'core',
            'pageSize': 1000,
            'sort': 'P_PDATE_D asc',
            'cursorMark': cursor,
        })
        if not data:
            break
        results = (data.get('resultList') or {}).get('result') or []
        if not results:
            break
        for rec in results:
            hit = evaluate_article(rec, cfg, exact_re, intro, max_yr, require_regex_in_ta=require_regex_in_ta)
            if not hit:
                continue
            cc = hit['country_code']
            if cc not in earliest or hit['year'] < earliest[cc]['year']:
                earliest[cc] = hit
        next_cursor = data.get('nextCursorMark')
        if not next_cursor or next_cursor == cursor or len(results) < 1000:
            break
        cursor = next_cursor


def discover_for_robot(filepath, cfg, max_pages=6, verbose=False, reset_pubmed=False):
    robot = json.loads(filepath.read_text(encoding='utf-8'))
    rid = robot['id']
    intro = robot.get('introduction_year')
    if not isinstance(intro, int):
        print(f"  Skipping {rid}: missing integer introduction_year", flush=True)
        return robot, [], 0

    max_yr = min(cfg.get('max_year', date.today().year), date.today().year)
    if intro > max_yr:
        return robot, [], 0

    pub_type_exclusions = (
        'NOT (PUB_TYPE:"Review" OR PUB_TYPE:"Systematic Review" OR PUB_TYPE:"Meta-Analysis" '
        'OR PUB_TYPE:"Editorial" OR PUB_TYPE:"Letter" OR PUB_TYPE:"Comment")'
    )
    exact_re = re.compile(cfg['regex'], re.I)
    earliest = {}

    # Pass 1: Title & Abstract matches in PubMed (SRC:MED)
    q_ta = f"SRC:MED AND ({cfg['query']}) AND PUB_YEAR:[{intro} TO {max_yr}] {pub_type_exclusions}"
    _scan_epmc_query(q_ta, cfg, exact_re, intro, max_yr, earliest, max_pages=max_pages, require_regex_in_ta=True)

    # Pass 2: Full-text Methods section matches in PubMed Central (for unambiguous model names)
    if cfg.get('methods_query'):
        q_meth = f"SRC:MED AND ({cfg['methods_query']}) AND PUB_YEAR:[{intro} TO {max_yr}] {pub_type_exclusions}"
        _scan_epmc_query(q_meth, cfg, exact_re, intro, max_yr, earliest, max_pages=3, require_regex_in_ta=False)

    discovered = sorted(earliest.values(), key=lambda h: (h['year'], h['country_code']))
    if verbose:
        for hit in discovered:
            print(f"    {hit['country_code']} ({hit['year']}): {hit['url']} | {hit['_title'][:68]}", flush=True)

    # Non-destructive merge: keep earliest year per country (or drop previous PubMed/DOI entries if --reset-pubmed)
    merged = {}
    for entry in robot.get('installations') or []:
        url = entry.get('url', '')
        if reset_pubmed and ('pubmed.ncbi.nlm.nih.gov' in url or 'doi.org/' in url):
            continue
        cc = entry['country_code'].upper()
        merged[cc] = dict(entry)

    added_or_earlier = 0
    for hit in discovered:
        cc = hit['country_code']
        clean_entry = {
            'country_code': cc,
            'year': hit['year'],
            'url': hit['url'],
            'type': hit['type'],
        }
        if cc not in merged or hit['year'] < merged[cc]['year']:
            merged[cc] = clean_entry
            added_or_earlier += 1

    final_list = sorted(merged.values(), key=lambda e: (e['year'], e['country_code']))
    return robot, final_list, added_or_earlier


def load_companies_by_robot():
    by_robot = {}
    if not COMPANIES_DIR.exists():
        return by_robot
    for p in sorted(COMPANIES_DIR.glob('*.json')):
        c = json.loads(p.read_text(encoding='utf-8'))
        for rid in c.get('robots') or []:
            by_robot[rid] = c
    return by_robot


def build_fallback_query(robot, company=None):
    """Build a conservative Europe PMC query for robots absent from ROBOT_QUERIES."""
    categories = robot.get('categories') or []
    if 'Simulation & Training' in categories:
        return None
    raw_name = (robot.get('name') or '').strip()
    clean_name = re.sub(r'\s*\([^)]*\)\s*', ' ', raw_name).strip()
    comp_name = ((company or {}).get('name') or '').strip()
    comp_short = re.sub(
        r'\b(?:Inc\.?|Ltd\.?|LLC|Corp\.?|Corporation|Co\.?|GmbH|AG|SA|S\.A\.|Medical|Surgical|Robotics|Technology|Technologies)\b',
        '',
        comp_name,
        flags=re.I,
    ).strip(' ,.')
    comp_token = comp_short if len(comp_short) >= 4 else (comp_name if len(comp_name) >= 4 else '')

    if len(clean_name) < 6 and not comp_token:
        return None

    name_esc = clean_name.replace('"', '')
    if comp_token:
        comp_esc = comp_token.replace('"', '')
        query = (
            f'(TITLE:"{name_esc}" OR ABSTRACT:"{name_esc}") '
            f'AND (TITLE:"{comp_esc}" OR ABSTRACT:"{comp_esc}") '
            f'AND (TITLE:"robot" OR TITLE:"robotic" OR ABSTRACT:"robotic")'
        )
    else:
        query = (
            f'(TITLE:"{name_esc}" OR ABSTRACT:"{name_esc}") '
            f'AND (TITLE:"surgical robot" OR ABSTRACT:"surgical robot" OR ABSTRACT:"robotic system")'
        )
    lc_status = (robot.get('lifecycle') or {}).get('status')
    return {
        'query': query,
        'regex': r'\b' + re.escape(name_esc) + r'\b',
        'default_type': 'clinical_trial' if lc_status == 'premarket' else 'commercial',
    }


def write_robot_installations(filepath, robot, installations):
    if not installations:
        return
    ordered = {}
    inserted = False
    for k, v in robot.items():
        if k == 'installations':
            continue
        ordered[k] = v
        if k == 'regulatory':
            ordered['installations'] = installations
            inserted = True
    if not inserted:
        ordered['installations'] = installations

    errs = validate_installations(ordered, filepath)
    if errs:
        raise ValueError(f"Validation error for {filepath.name}: {errs}")

    filepath.write_text(json.dumps(ordered, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description='Discover verified first-in-country robot installations via Europe PMC (PubMed).')
    parser.add_argument('--robot', type=str, help='Single robot ID to process (e.g. intuitive_da_vinci_Xi)')
    parser.add_argument('--all', action='store_true', help='Process all configured clinical & research robots')
    parser.add_argument('--include-unconfigured', action='store_true', help='Include robots without curated ROBOT_QUERIES entries using conservative fallback queries')
    parser.add_argument('--list-missing', action='store_true', help='List robot IDs not covered by curated ROBOT_QUERIES and exit')
    parser.add_argument('--write', action='store_true', help='Write merged installations back to public/robots/*.json')
    parser.add_argument('--verbose', action='store_true', help='Print each discovered country and paper title')
    parser.add_argument('--reset-pubmed', action='store_true', help='Replace previous PubMed/DOI entries while preserving curated press releases')
    parser.add_argument('--workers', type=int, default=4, help='Concurrent robots to query (default: 4)')
    args = parser.parse_args()

    files_by_id = {}
    robots_by_id = {}
    for p in sorted(ROBOTS_DIR.glob('*.json')):
        d = json.loads(p.read_text(encoding='utf-8'))
        files_by_id[d['id']] = p
        robots_by_id[d['id']] = d

    if args.list_missing:
        missing = [rid for rid in sorted(files_by_id) if rid not in ROBOT_QUERIES]
        print(f"Unconfigured robots ({len(missing)}/{len(files_by_id)}):")
        for rid in missing:
            print(f"  {rid} ({robots_by_id[rid].get('name', rid)})")
        return

    if not args.robot and not args.all:
        parser.error('Specify --robot <id>, --all, or --list-missing')

    companies_by_robot = load_companies_by_robot()
    if args.robot:
        target_ids = [args.robot]
    elif args.include_unconfigured:
        target_ids = list(dict.fromkeys(list(ROBOT_QUERIES.keys()) + sorted(files_by_id.keys())))
    else:
        target_ids = list(ROBOT_QUERIES.keys())

    valid_targets = []
    for rid in target_ids:
        if rid not in files_by_id:
            print(f"Robot file not found for '{rid}'.", flush=True)
            continue
        cfg = ROBOT_QUERIES.get(rid)
        if cfg is None:
            if not args.include_unconfigured:
                print(f"No query configured for '{rid}' (pass --include-unconfigured to use fallback query).", flush=True)
                continue
            cfg = build_fallback_query(robots_by_id[rid], companies_by_robot.get(rid))
            if cfg is None:
                continue
        valid_targets.append((rid, files_by_id[rid], cfg))

    total_countries = 0
    total_new = 0

    def process_one(item):
        rid, filepath, cfg = item
        robot, final_list, delta = discover_for_robot(
            filepath, cfg, verbose=args.verbose, reset_pubmed=args.reset_pubmed
        )
        prev_count = len(robot.get('installations') or [])
        if args.write and final_list:
            write_robot_installations(filepath, robot, final_list)
        return rid, prev_count, len(final_list), delta

    workers = max(1, min(args.workers, len(valid_targets) or 1))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(process_one, item) for item in valid_targets]
        for fut in as_completed(futures):
            rid, prev_count, new_count, delta = fut.result()
            print(f"{rid:30s}: {prev_count:2d} -> {new_count:2d} countries (+{delta} new/earlier)", flush=True)
            total_countries += new_count
            total_new += delta

    print(f"\nDone. Total installation records across processed robots: {total_countries} (+{total_new} new/earlier).", flush=True)
    if not args.write:
        print("(Dry run — re-run with --write to save changes.)", flush=True)


if __name__ == '__main__':
    main()
