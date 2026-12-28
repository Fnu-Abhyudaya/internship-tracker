"""Keyword and location matching for filtering job postings."""

import re

# ===== ROLES TO INCLUDE =====
ROLE_KEYWORDS = [
    'mechanical engineer', 'mechanical engineering', 
    'equipment engineering', 'equipment engineer', 
    'mechanical intern', 'mechanical engineering intern',
    'mechanical design', 'mechanical design engineer',
    'me intern', 'hardware engineer', 'hardware engineering',
    'hardware intern', 'product design engineer',
    'product designer', 'cad engineer', 'design engineer',
    'design engineering', 'r&d engineer',
    'research and development engineer', 'manufacturing engineer',
    'manufacturing engineering', 'manufacturing intern',
    'production engineer', 'production engineering',
    'process engineer', 'process engineering',
    'quality engineer', 'quality engineering',
    'reliability engineer', 'reliability engineering',
    'test engineer', 'testing engineer', 'test engineering',
    'validation engineer', 'validation engineering',
    'simulation engineer', 'fea engineer',
    'finite element analysis', 'cfd engineer',
    'computational fluid dynamics', 'thermal engineer',
    'thermal engineering', 'thermal management',
    'structural engineer', 'structural engineering',
    'stress engineer', 'stress engineering',
    'materials engineer', 'materials engineering',
    'mechatronics', 'mechatronics engineer',
    'mechatronics engineering', 'robotics engineer',
    'robotics engineering', 'automation engineer',
    'automation engineering', 'systems engineer',
    'systems engineering', 'aeronautical engineer',
    'aerospace engineer', 'aerospace engineering',
    'automotive engineer', 'automotive engineering',
    'hvac engineer', 'hvac engineering',
    'tooling engineer', 'tooling engineering',
    'plant engineer', 'plant engineering',
    'facilities engineer', 'facilities engineering',
    'maintenance engineer', 'project engineer',
    'project engineering', 'engineering intern', 'mechanical', 
    'product', 'development',
    'fall', 'spring', 'summer',
    '2026', '2027', 'new',
]

# Whole-word style includes, so "Careers" (a site menu link),
# "upgrade" or "gradient" don't count as matches.
ROLE_PATTERNS = [
    r'\bgrad',          # grad, graduate, graduating
    r'\bcareer\b',      # early career, career program
    r'\bearly\b',       # early career, early talent
]

# New-grad / early-career matches for mechanical engineers. Senior
# versions of these titles are kept too.
NEW_GRAD_PATTERNS = [
    # New-grad level words, only when the title is also an engineering one
    # (so "Entry Level Warehouse Associate" is not picked up)
    r'\b(entry[- ]level|junior|jr|associate|trainee|rotation(al)?|'
    r'university|college|apprentice)\b.*\b(engineer|engineering|cad|drafter)\b',
    r'\b(engineer|engineering|cad|drafter)\b.*\b(entry[- ]level|junior|jr|'
    r'associate|trainee|rotation(al)?|university|college|apprentice)\b',
    r'\bengineer(ing)?,? (i|1)\b',               # Engineer I, Engineer 1
    r'\bengineer[- ]in[- ]training\b', r'\beit\b',
    # Common first jobs for mechanical graduates
    r'\bapplications? engineer', r'\bfield engineer',
    r'\bindustrial engineer', r'\bpackaging engineer',
    r'\bcontinuous improvement engineer', r'\bnpi engineer',
    r'\bcommissioning engineer', r'\benergy engineer',
    r'\bpiping (engineer|designer)', r'\bcad (designer|technician|drafter)',
    r'\bhvac designer', r'\bdrafter\b',
]



# ===== ROLES TO EXCLUDE =====
# Any role title containing these will be REJECTED,
# even if it matches an inclusion keyword above.
EXCLUDE_KEYWORDS = [
    'civil', 'marketing', 'fire', 'machine learning',
    'software', 'computer', 'algorithm', 'communication',
    'operations', 'sales', 'media', 'chemical',
    'supply', 'chain', 'electrical', 'accounting',
    'finance', 'logistic', 'cybersecurity', 'tax',
    'construction', 'procurement', 'management',
    'data', 'purchasing', 'analytics', 'geology',
    'human resource', 'business',
]

# Whole-word-only excludes (to avoid false positives like
# "ITar" matching "it", "ITS" matching "its", etc.)
EXCLUDE_WHOLE_WORDS = [
    'it', 'hr',
    # Internships / co-ops (whole words, so "Internal" and
    # "International" job titles are NOT excluded)
    'intern', 'interns', 'internship', 'internships',
    'coop', 'coops', 'co-op', 'co-ops', 'co op', 'co ops',
]


# ===== SEARCH TERMS USED WHEN QUERYING SITES =====
SEARCH_KEYWORDS = [
    'intern',
    'mechanical',
    'engineer',
    'design',
    'hardware',
    'manufacturing',
    'equipment',
    'cell',
    'quality',
    'grad',
    '2027',
    'career',
    'early',
    'entry level',
    'rotational',
]


# ===== US LOCATION DETECTION =====
US_LOCATION_TOKENS = [
    'united states', 'united states of america', 'usa', 'u.s.',
    'u.s.a', 'us-', ', us', '(us)', ' us ',
]

US_STATES = [
    'alabama', 'alaska', 'arizona', 'arkansas', 'california',
    'colorado', 'connecticut', 'delaware', 'florida', 'georgia',
    'hawaii', 'idaho', 'illinois', 'indiana', 'iowa', 'kansas',
    'kentucky', 'louisiana', 'maine', 'maryland', 'massachusetts',
    'michigan', 'minnesota', 'mississippi', 'missouri', 'montana',
    'nebraska', 'nevada', 'new hampshire', 'new jersey',
    'new mexico', 'new york', 'north carolina', 'north dakota',
    'ohio', 'oklahoma', 'oregon', 'pennsylvania', 'rhode island',
    'south carolina', 'south dakota', 'tennessee', 'texas',
    'utah', 'vermont', 'virginia', 'washington', 'west virginia',
    'wisconsin', 'wyoming', 'district of columbia',
]

US_STATE_CODES_COMMA = [
    ' al,', ' ak,', ' az,', ' ar,', ' ca,', ' co,', ' ct,',
    ' de,', ' fl,', ' ga,', ' hi,', ' id,', ' il,', ' in,',
    ' ia,', ' ks,', ' ky,', ' la,', ' me,', ' md,', ' ma,',
    ' mi,', ' mn,', ' ms,', ' mo,', ' mt,', ' ne,', ' nv,',
    ' nh,', ' nj,', ' nm,', ' ny,', ' nc,', ' nd,', ' oh,',
    ' ok,', ' or,', ' pa,', ' ri,', ' sc,', ' sd,', ' tn,',
    ' tx,', ' ut,', ' vt,', ' va,', ' wa,', ' wv,', ' wi,',
    ' wy,', ' dc,',
]

US_STATE_2LETTER = {
    'AL', 'AK', 'AZ', 'AR', 'CA', 'CO', 'CT', 'DE',
    'FL', 'GA', 'HI', 'ID', 'IL', 'IN', 'IA', 'KS',
    'KY', 'LA', 'ME', 'MD', 'MA', 'MI', 'MN', 'MS',
    'MO', 'MT', 'NE', 'NV', 'NH', 'NJ', 'NM', 'NY',
    'NC', 'ND', 'OH', 'OK', 'OR', 'PA', 'RI', 'SC',
    'SD', 'TN', 'TX', 'UT', 'VT', 'VA', 'WA', 'WV',
    'WI', 'WY', 'DC',
}


def matches_role_keywords(title: str) -> bool:
    """Check if title matches inclusion keywords AND
    does NOT match any exclusion keyword."""
    if not title:
        return False

    lower = title.lower()

    # First check exclusions - if any match, reject immediately
    for bad_kw in EXCLUDE_KEYWORDS:
        if bad_kw in lower:
            return False

    # Whole-word excludes (avoid false positives)
    import re
    for bad_word in EXCLUDE_WHOLE_WORDS:
        if re.search(r'\b' + re.escape(bad_word) + r'\b', lower):
            return False

    # Then check inclusions
    for kw in ROLE_KEYWORDS:
        if kw in lower:
            return True

    for pattern in ROLE_PATTERNS:
        if re.search(pattern, lower):
            return True

    for pattern in NEW_GRAD_PATTERNS:
        if re.search(pattern, lower):
            return True

    return False


# Addresses that end in another country. Without this, words such as
# "de" in "Villa de Garcia, Mexico" pass for a state code (Delaware).
FOREIGN_ENDING = re.compile(
    r'(?<!new )\b(mexico|canada|germany|india|singapore|spain|israel|china|'
    r'japan|malaysia|brazil|france|italy|poland|ireland|united kingdom|'
    r'netherlands|belgium|switzerland|austria|czech republic|hungary|'
    r'romania|thailand|vietnam|philippines|indonesia|taiwan|korea|'
    r'australia|costa rica|colombia|argentina|chile|turkey|sweden)\W*$')

# "Pune, MH, IN, 411014" or "Toronto, ON, CA": city, region, country code.
# The last code is a country (India, Canada), not Indiana or California,
# when the part before it is not a US state.
CITY_REGION_COUNTRY = re.compile(
    r'^[^,;|]+,\s*([^,;|]+),\s*'
    r'(IN|DE|CA|CO|AR|IL|MA|MD|ME|MT|PA|AL|GA|LA|SC|SD|NE|MN|MO|MS|VA)'
    r'(?=\s*(?:,\s*[\w -]*\d[\w -]*)?\s*(?:$|\+))')
INDIAN_POSTCODE = re.compile(r',\s*IN,?\s*\d{6}\b')


def _is_foreign_code(location: str) -> bool:
    if INDIAN_POSTCODE.search(location):
        return True
    m = CITY_REGION_COUNTRY.search(location)
    if not m:
        return False
    region = m.group(1).strip()
    if len(region) in (2, 3) and region.isupper():
        return region not in US_STATE_2LETTER and region not in ('US', 'USA')
    return region.lower() in FOREIGN_REGIONS


FOREIGN_REGIONS = {
    'maharashtra', 'karnataka', 'tamil nadu', 'telangana', 'haryana',
    'gujarat', 'uttar pradesh', 'west bengal', 'andhra pradesh', 'kerala',
    'rajasthan', 'delhi', 'madhya pradesh', 'ontario', 'quebec',
    'british columbia', 'alberta', 'manitoba', 'saskatchewan',
    'nova scotia', 'new brunswick', 'bavaria', 'bayern', 'hessen',
}


def is_us_location(location: str) -> bool:
    if not location or location.lower() == 'n/a':
        return True

    if FOREIGN_ENDING.search(location.lower()) and not re.search(
            r'united states|\busa\b', location.lower()):
        return False
    if _is_foreign_code(location):
        return False

    lower = ' ' + location.lower() + ' '

    for token in US_LOCATION_TOKENS:
        if token in lower:
            return True

    for state in US_STATES:
        if state in lower:
            return True

    for code in US_STATE_CODES_COMMA:
        if code in lower:
            return True

    parts = location.replace(',', ' ').split()
    for part in parts:
        if len(part) == 2 and part.upper() in US_STATE_2LETTER:
            return True

    return False
