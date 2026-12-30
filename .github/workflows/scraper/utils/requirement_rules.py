"""Decides from the text of a job page whether the job is ruled out.

A job is removed when the page says that it
  1. needs a US person, US citizenship or a security clearance, or
  2. needs 5 or more years of experience.

Kept, on purpose:
  * ranges that start below 5 ("3-5 years")
  * alternatives where one is below 5 ("Bachelor's and 5 years, or
    Master's and 3 years")
  * wishes ("5+ years preferred", "clearance is a plus")
  * equal-opportunity text that only mentions citizenship
When the wording leaves it open, the job is kept with a note.
"""

import re
from dataclasses import dataclass

MIN_YEARS = 5
MAX_YEARS = 25      # "over 60 years of experience" is about the company


@dataclass
class Verdict:
    remove: str = ''    # why the job is removed ('' = keep)
    quote: str = ''     # the words on the page that decided it
    note: str = ''      # for kept jobs: something to double-check


# ---------------------------------------------------------------- text

def _normalize(text):
    text = (text.replace('\u2019', "'").replace('\u2018', "'")
            .replace('\u00a0', ' ').replace('\u200b', '')
            .replace('\u2011', '-').replace('\u2010', '-')
            .replace('\u2013', '-').replace('\u2014', '-')
            .replace('\u2212', '-').replace('\uff0b', '+'))
    text = re.sub(r'\bU\. ?S\. ?A\b\.?', 'US', text)
    text = re.sub(r'\bU\. ?S\b\.?', 'US', text)
    text = re.sub(r'\b(United States of America|United States|USA)\b', 'US',
                  text, flags=re.I)
    # Full stops that don't end a sentence
    text = re.sub(r'\b(e\.g|i\.e|etc|yrs?|min|Sr|Jr|B\.S|M\.S|Ph\.D|B\.A|'
                  r'approx|incl|equiv|exp)\.(?=[\s,)])', r'\1', text)
    return text


_PREFERRED = (r"\b(prefer\w*|desir(ed|able)|a plus|is a bonus|bonus|"
              r"nice[- ]to[- ]have\w*|ideally|(is|are|be) ideal|advantageous|an advantage|"
              r"an asset|highly valued|good to have)\b")
_FIRM = r'\b(required|requires?|minimum|min|must|at least|mandatory)\b'
_HEADING = (r'\b(qualifications?|requirements?|required|responsibilit\w+|'
            r'dut(y|ies)|skills?|benefits?|education|experience|about|'
            r'what (you|we)|who (you|we)|you (have|bring|will)|'
            r'basic|minimum|must[- ]haves?|perks|compensation|salary|'
            r'summary|overview|description|competenc\w+|abilities)\b')


# A heading over a list of wishes is made of nothing but these words
# ("Preferred Skills and Experience"); "PE license preferred" is not one
_WISH_WORDS = re.compile(
    r"^(prefer\w*|desir(ed|able)|nice|to|have|haves|nice-to-haves?|bonus|"
    r"points?|plus|pluses|ideal\w*|good|a|is|the|and|or|of|if|you|also|"
    r"additional|other|highly|strongly|but|not|required|would|be|great|"
    r"these|are|even|better|set|you'll|what|"
    r"education\w*|experiences?|skills?|skillsets?|qualifications?|"
    r"requirements?|knowledge|abilit(y|ies)|capabilit(y|ies)|"
    r"competenc(y|ies)|background|attributes|traits|characteristics|"
    r"criteria|credentials?|certifications?|licens\w+|technical|"
    r"professional|work|job|candidates?|profile|assets?)$", re.I)


def _is_wish_heading(line):
    words = re.findall(r"[A-Za-z][A-Za-z'-]*", line)
    if not words or len(words) > 10 or \
            not re.search(_PREFERRED + r'|\bplus(es)?\b', line, re.I):
        return False
    return all(_WISH_WORDS.match(w) for w in words) or (
        line.endswith(':') and len(words) <= 7)


def _is_heading(line):
    return (len(line) <= 70 and not re.search(r'\d', line)
            and not _YEARS_RE.search(line)
            and len(line.split()) <= 9
            and not re.search(r'[.;,]$', line)
            and (line.endswith(':') or line[:1].isupper())
            and (_is_wish_heading(line) or not re.search(
                _PREFERRED, line, re.I))
            and bool(re.search(_HEADING + '|' + _PREFERRED, line, re.I)))


def _sentences(text):
    """List of (sentence, heading is about wishes)."""
    out, wish = [], False
    for line in _normalize(text).split('\n'):
        line = re.sub(r'\s+', ' ', line).strip(' \t*\u2022\u00b7\u25cf-')
        if not line:
            continue
        if _is_heading(line):
            wish = _is_wish_heading(line) and not re.search(
                r'(?<!not )\b(required|minimum|basic)\b', line, re.I)
            out.append((line, wish))
            continue
        for part in re.split(r'(?<=[.;!?])\s+(?=[A-Z0-9(\u2022*-])', line):
            if part.strip():
                out.append((part.strip(), wish))
    return out


def _quote(sentence, start=0, end=0):
    if len(sentence) <= 240:
        return sentence
    left = max(0, start - 90)
    right = min(len(sentence), max(end, start) + 120)
    return (('...' if left else '') + sentence[left:right].strip()
            + ('...' if right < len(sentence) else ''))


# ------------------------------------------ citizenship and clearance

_CITIZEN = (r'((?<!non-)(?<!non )(?<!not )\bUS ?-?(citizen(ship|s)?|persons?|nationals?)\b|'
            r'\b(citizens?|nationals?) of the US\b|'
            r'\bAmerican citizen(ship|s)?\b|'
            r'\bUS \((citizen|person)|'
            r'\b(proof of|sole|only) (US )?citizenship\b|'
            r'\bcitizenship (is )?required\b)')
_CLEARANCE = (r"(\b(security|secret|government|DoD|DOE|DHS|federal|"
              r"national security|TS|SCI|[QL]|personnel|interim|facility) "
              r"?-?(level )?(security )?clearances?\b|"
              r"\btop[- ]secret\b|\bTS ?/ ?SCI\b|"
              r"\bclearances? (level|eligibility|required)\b|"
              r"\b(obtain|maintain|hold|possess)\w* "
              r"(and (maintain|hold) )?(an? |the )?"
              r"(active |current |required |appropriate |necessary )*"
              r"(US |DoD |DOE |government |security |secret )*clearance\b)")

# The sentence isn't about what the applicant needs to be
_NOT_NEEDED = (
    r"\b(regardless|without regard|irrespective|discriminat\w*|"
    r"equal (employment )?opportunity|protected (class|veteran|by law)|"
    r"national origin|e-?verify)\b|"
    r"\b(not|n't|never|no|without|non[- ]?) ?(\w+ ){0,4}"
    r"(required?|requires?|needed|necessary|clearance|citizenship)\b|"
    r"\bclearance( required| level| type)?s? ?[:?-] ?(none|no|n/?a|not)\b|"
    r"\brequired\? ?no\b"
)
# Other people are welcome too, so it is no requirement
_OTHERS_WELCOME = (
    r"\b(authori[sz]ed|eligible|authori[sz]ation|eligibility|"
    r"legally|right|permitted) (to|for) (legally )?(work|employment)\b|"
    r"\bwork (authori[sz]ation|visa|permit)|\bvalid visa|\bH-?1B|"
    r"\bemployment authori[sz]ation|\bvisa (holder|sponsor)|\bEAD\b"
)
_NEED = (
    r"\b(must|required?|requires?|requiring|requirement|only|need(s|ed)?|"
    r"shall|limited to|restricted to|necessary|mandatory|condition of|"
    r"contingent|eligib\w+|ability to|able to|obtain|maintain|possess\w*|"
    r"active|current|proof of|qualify|has to|have to|will be)\b"
)
_MAYBE = (r"\b(if|when|may|might|could|some (positions?|roles?|jobs?)|"
          r"certain (positions?|roles?|jobs?)|depending|if (required|needed|"
          r"applicable)|where (required|applicable|the (position|role|job))|as (needed|required))\b")


def _check_status(sentences):
    note = ''
    for i, (s, wish) in enumerate(sentences):
        citizen = re.search(_CITIZEN, s, re.I)
        clearance = re.search(_CLEARANCE, s, re.I)
        hit = citizen or clearance
        if not hit:
            continue
        if re.search(_NOT_NEEDED, s, re.I):
            # "US citizenship is required ... not able to sponsor" still
            # counts when the requirement itself is spelled out
            if not re.search(r"\b(must be|required to be|requires?) (an? )?"
                             r"(\(?i\)? ?)?US (citizen|person|national)|"
                             r"\bUS citizenship (is )?required", s, re.I) \
                    or re.search(r"\b(not|n't)( \w+){0,3} (required|require|"
                                 r"need|have to)\b", s, re.I):
                continue
        # A question or answer on the application form
        if '?' in s[-3:] or re.match(r'(yes|no|I am|I\'m|I have)\b', s):
            note = note or f'Application form asks: "{_quote(s)}"'
            continue
        what = ('US person or citizenship required' if citizen
                else 'Security clearance required')
        if citizen and not clearance and \
                re.search(_OTHERS_WELCOME, s, re.I) and \
                not re.search(r"\bUS persons?\b|\bITAR\b|\bexport", s, re.I) \
                and not re.search(r"\bcitizenship (is )?(required|"
                                  r"must)|\bmust (be|have|possess) (an? )?US "
                                  r"citizen(ship)?\b(?! or\b|,|/| and\b)",
                                  s, re.I):
            continue
        quote = _quote(s, hit.start(), hit.end())
        # A bare label: "Clearance Required: Secret", "US Citizen",
        # "Security Clearance" followed by "None"
        nxt = sentences[i + 1][0].lower() if i + 1 < len(sentences) else ''
        if len(s) <= 45 and re.match(
                r"(none|no|not required|n/?a|not applicable)\b", nxt):
            continue
        if (wish or re.search(_PREFERRED, s, re.I)) and \
                not re.search(r'\b(is required|must)\b', s, re.I):
            note = note or f'Preferred, not required: "{quote}"'
        elif re.match(r'(if|when|where)\b', s, re.I) and not re.search(
                r'\bmust\b', s, re.I) or re.search(
                r'\bmay include\b|\b(assess|determine|verify)\b(?!.*\bmust '
                r'be\b)', s, re.I):
            note = note or f'May need US status or clearance: "{quote}"'
        elif re.search(_MAYBE, s, re.I) and not re.search(
                r"\b(must be|required to be|is required|requires|"
                r"ability to|must)\b", s, re.I) or re.search(
                r"\bnon-? ?US persons?\b", s, re.I) and not re.search(
                r"\bmust\b", s, re.I):
            note = note or f'May need US status or clearance: "{quote}"'
        elif re.search(_NEED, s, re.I) or (
                len(s) <= 60 and (citizen or re.search(
                    r'\b(secret|TS|SCI)\b', s, re.I))):
            return Verdict(remove=what, quote=quote)
        else:
            note = note or f'Mentions US status or clearance: "{quote}"'
    return Verdict(note=note)


# ------------------------------------------------- years of experience

_WORDS = {w: n for n, w in enumerate(
    'zero one two three four five six seven eight nine ten eleven twelve '
    'thirteen fourteen fifteen'.split())}
_WORDS['twenty'] = 20
_NUM = r'(\d{1,2}(?:\.\d)?|' + '|'.join(_WORDS) + r')'
_PAREN = r'(?:\s?\(\s?\d{1,2}\s?\+?\s?\))?'
_YEARS_RE = re.compile(
    r'(?<![\d$.,/])\b' + _NUM + _PAREN + r'\s?(?:\+|plus\b)?\s?'
    r'(?:(?:years?|yrs?)?\s?(?:-|to|or|through|and)\s?(more\b|' + _NUM + _PAREN +
    r'))?\s?(?:\+|plus\b)?\s?(?:or more|or greater|or above|and above)?'
    r"[\s-]?\(?(?:years?|yrs?)\b\)?'?", re.I)
_LABEL_RE = re.compile(
    r"\b(?:years?|yrs?)(?: of)?(?: \w+){0,2} experience(?: required)?"
    r"\s?[:\-]\s?(?:minimum |at least )?" + _NUM, re.I)
_LOW_SIDE = (r"\b(up to|less than|under|fewer than|maximum( of)?|max( of)?|"
             r"no more than|not more than|within( the)?( last| past| next)?|"
             r"(last|past|next|first|every|previous|after|for the|each)|"
             r"below|within \w+)\s*$")
_ABOUT_COMPANY = (
    r"\b(we|our|we've|company|founded|history|family[- ]owned|in business|"
    r"serving|leader|heritage|tradition|trusted|has been|have been|"
    r"since \d{4}|combined|collective)\b")
_NOT_WORK = (r"\b(ago|of age|years? old|age or older|vest\w*|anniversar\w*|"
             r"of service|tenure|seniority|pto|vacation|contract|warranty|"
             r"degree program|401|tuition|lease|term of|driving record)\b")


def _to_number(word):
    word = word.lower()
    return _WORDS[word] if word in _WORDS else float(word)


def _years_in(s, about_experience):
    """Lowest number of years in each mention, with its place."""
    found = []
    for m in _YEARS_RE.finditer(s):
        low = _to_number(m.group(1))
        before, after = s[:m.start()], s[m.end():]
        if re.search(_LOW_SIDE, before[-25:], re.I):
            low = 0
            if re.search(r'(last|past|next|first|every|previous|after|each|'
                         r'within\W+\w*)\s*$', before[-20:], re.I):
                continue
        if low > MAX_YEARS:
            continue
        # Only for people without the degree the job normally asks for
        if re.search(r"\b(in lieu of|in the absence of|if|without)\b"
                     r"[^.;]{0,160}$", before, re.I) and \
                re.search(r'\b(degree|diploma)\b', before[-170:], re.I):
            continue
        near = before[-90:] + ' ' + after[:130]
        starts_line = re.match(
            r'^\W*(a |an )?(minimum|min|at least|must have|requires?|over|'
            r'more than|typically|approximately|approx|\W)*( of)?\W*$',
            before, re.I) and re.match(
            r"\s?(of|in|as|with|working|design\w+|relevant|related|"
            r"professional|manag\w+|engineering|industry|direct|hands|"
            r"progressive|manufactur\w+|mechanical|minimum|required|\W*$)\b"
            r"|\W*$", after.strip(), re.I)
        # "7+ years supporting ..." speaks for itself; "for 9+ years" doesn't
        plain = (re.search(r'\+|\bplus\b|more', m.group(0))
                 or re.search(r'(minimum|min|at least)( of)?\W*$',
                              before, re.I)) and not re.search(
            r'\b(for|past|last|over|than|nearly|almost|with over)\W*$',
            before, re.I)
        if not (re.search(r"\bexp(erience|erienced|\b)", near, re.I)
                or starts_line or plain or about_experience):
            continue
        if re.search(_NOT_WORK, after[:35] + ' ' + before[-15:], re.I):
            continue
        if re.search(_ABOUT_COMPANY, before, re.I) and not re.search(
                _FIRM + r'|\b(you|candidate|applicant|looking|seeking)\b',
                before, re.I):
            continue
        found.append((low, m.start(), m.end()))
    for m in _LABEL_RE.finditer(s):
        found.append((_to_number(m.group(1)), m.start(), m.end()))
    return found


def _is_choice(sentences, i):
    """One of several answers to pick from ("0-2 years", "3-5 years",
    "10+ years"), as on application forms."""
    def bare(j):
        return 0 <= j < len(sentences) and re.fullmatch(
            r'\W*(less than |more than |over )?' + _YEARS_RE.pattern
            + r'(\W*(of )?experience)?\W*', sentences[j][0], re.I)
    return bare(i) and (bare(i - 1) or bare(i + 1))


# Levels of schooling, to spot "Bachelor's + 5 years, Master's + 3 years"
_LEVELS = [
    r"\bbachelor|\bb\.?s\.?c?\b|\bb\.?a\b|\bbsme|\bbsee|\bb\.?eng\b|"
    r"\bundergraduate|\bfour[- ]year|\b4[- ]year",
    r"\bmaster|\bm\.?s\.?c?\b|\bmsme|\bmsee|\bm\.?eng\b|\badvanced degree",
    r"\bph\.?d|\bdoctora",
    r"\bhigh school|\bhs\b|\bged\b|\bdiploma",
    r"\bassociate'?s?\b",
    r"\b(no|without( a)?|lieu of( a)?) degree|\bnon-?degree",
]


# One posting for several grades: "2+ years for level II, 5+ for senior"
_GRADE = re.compile(
    r"\blevels?\b|\b(engineer|designer|technician|specialist|scientist) "
    r"(I{1,3}|IV|[1-4])\b", re.I)


_GRADE_LABEL = re.compile(
    r"^\W*(staff|senior|sr|junior|jr|mid|principal|lead|entry|intermediate)"
    r"\b[^.\d]{0,30}?(:|\s\d)", re.I)


def _names_grade(line):
    return bool(_GRADE.search(line[:60]) or _GRADE_LABEL.search(line))


def _levels(text):
    return {i for i, p in enumerate(_LEVELS) if re.search(p, text, re.I)}


def _offers_choice(s, firm):
    """True when the numbers of years in the sentence are alternatives."""
    firm = sorted(firm, key=lambda f: f[1])
    for a, b in zip(firm, firm[1:]):
        between = s[a[2]:b[1]]
        if re.search(r'\b(or|in lieu)\b.{0,30}$', between, re.I):
            return True
        if re.search(r'\bor\b', between, re.I) and _levels(between):
            return True
        if _GRADE.search(between) and _GRADE.search(s[b[2]:] + s[:a[1]]):
            return True
    if len(firm) > 1 and len(_levels(s)) > 1 and \
            _levels(s[firm[0][2]:]):
        return True
    return False


def _degree_alone_is_enough(s, first):
    """ "Associate's degree or five years of drafting experience" """
    before = s[:first[1]]
    return bool(_levels(before) or re.search(r'\bdegree\b', before, re.I)
                ) and bool(re.search(
        r"\b(or|in lieu of)\b\W*((a )?(minimum|min|at least|an?)\W*(of )?|"
        r"((a )?high school|hs|ged|associate|no degree|diploma)"
        r"[^.;]{0,50})?\W*$", before, re.I))


def _merge_alternatives(sentences):
    """Join lines that belong to one either/or requirement."""
    out = []
    for s, wish in sentences:
        if out:
            prev, prev_wish = out[-1]
            joined = (re.match(r'(and/)?or\b', s, re.I)
                      or re.search(r'\b(and/)?or[:\s-]*$', prev, re.I))
            both = (_YEARS_RE.search(s) and _YEARS_RE.search(prev)
                    and _levels(s) and _levels(prev)
                    and _levels(s) != _levels(prev)
                    or _YEARS_RE.search(s) and _YEARS_RE.search(prev)
                    and _names_grade(s) and _names_grade(prev))
            if (joined or both) and len(prev) < 700:
                out[-1] = (prev + (' ' if joined else ' or ') + s,
                           prev_wish and wish)
                continue
        out.append((s, wish))
    return out


def _is_wish(s, start, end):
    """True when the years themselves are only a wish."""
    clause_start = max(s.rfind(c, 0, start) for c in ',;:(')
    ends = [p for p in (s.find(c, end) for c in ',;()') if p >= 0]
    clause = s[clause_start + 1:min(ends) if ends else len(s)]
    if re.search(_PREFERRED, clause, re.I):
        return True
    return bool(re.search(_PREFERRED, s, re.I)
                and not re.search(_FIRM, s, re.I)
                and not re.search(r'\bpreferably\b', s[end:], re.I))


def _check_years(sentences):
    note = ''
    about_experience = False
    sentences = [x for i, x in enumerate(sentences)
                 if not _is_choice(sentences, i)]
    for s, wish in _merge_alternatives(sentences):
        if _is_heading(s):
            about_experience = bool(re.search(
                r'^\W*(\w+ ){0,3}experience\W*(required\W*)?$', s, re.I))
            continue
        found = _years_in(s, about_experience)
        about_experience = False
        if not found:
            continue
        firm = [f for f in found if not _is_wish(s, f[1], f[2])]
        if wish or not firm:
            top = max(found)
            if top[0] >= MIN_YEARS and min(found)[0] >= MIN_YEARS:
                note = note or ('Prefers 5+ years, not required: "'
                                + _quote(s, top[1], top[2]) + '"')
            continue
        # Several numbers in one statement are alternatives when it says
        # "or"; otherwise each one is needed
        years = (min if _offers_choice(s, firm) else max)(firm)
        if years[0] >= MIN_YEARS and not _degree_alone_is_enough(
                s, min(firm, key=lambda f: f[1])):
            return Verdict(
                remove=f'{years[0]:g}+ years of experience required',
                quote=_quote(s, years[1], years[2]))
        if max(firm)[0] >= MIN_YEARS:
            top = max(firm)
            note = note or ('5+ years on one of several routes: "'
                            + _quote(s, top[1], top[2]) + '"')
    return Verdict(note=note)


def judge(text):
    """Read a job page's text and return a Verdict."""
    sentences = _sentences(text)
    status = _check_status(sentences)
    if status.remove:
        return status
    years = _check_years(sentences)
    if years.remove:
        return years
    return Verdict(note='; '.join(n for n in (status.note, years.note) if n))
