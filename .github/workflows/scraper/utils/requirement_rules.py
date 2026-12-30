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
              r"nice[- ]to[- ]have\w*|ideally|advantageous|an advantage|"
              r"an asset|highly valued|good to have)\b")
_FIRM = r'\b(required|requires?|minimum|min|must|at least|mandatory)\b'
_HEADING = (r'\b(qualifications?|requirements?|required|responsibilit\w+|'
            r'dut(y|ies)|skills?|benefits?|education|experience|about|'
            r'what (you|we)|who (you|we)|you (have|bring|will)|'
            r'basic|minimum|must[- ]haves?|perks|compensation|salary|'
            r'summary|overview|description|competenc\w+|abilities)\b')


def _is_heading(line):
    return (len(line) <= 70 and not re.search(r'\d', line)
            and not _YEARS_RE.search(line)
            and len(line.split()) <= 9
            and not re.search(r'[.;,]$', line)
            and (line.endswith(':') or line[:1].isupper())
            and bool(re.search(_HEADING + '|' + _PREFERRED, line, re.I)))


def _sentences(text):
    """List of (sentence, heading is about wishes)."""
    out, wish = [], False
    for line in _normalize(text).split('\n'):
        line = re.sub(r'\s+', ' ', line).strip(' \t*\u2022\u00b7\u25cf-')
        if not line:
            continue
        if _is_heading(line):
            wish = bool(re.search(_PREFERRED, line, re.I)) and \
                not re.search(r'\b(required|minimum|basic)\b', line, re.I)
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

_CITIZEN = (r'(\bUS ?-?(citizen(ship|s)?|persons?|nationals?)\b|'
            r'\b(citizens?|nationals?) of the US\b|'
            r'\bAmerican citizen(ship|s)?\b|'
            r'\bUS \(?(citizen|person)|'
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
_MAYBE = (r"\b(may|might|could|some (positions?|roles?|jobs?)|"
          r"certain (positions?|roles?|jobs?)|depending|if (required|needed|"
          r"applicable)|where (required|applicable)|as (needed|required))\b")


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
        if wish or re.search(_PREFERRED, s, re.I) and \
                not re.search(r'\b(required|must)\b', s, re.I):
            note = note or f'Preferred, not required: "{quote}"'
        elif re.search(_MAYBE, s, re.I) and not re.search(
                r"\b(must be|required to be|is required|requires)\b",
                s, re.I):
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
_NOT_WORK = (r"\b(of age|years? old|age or older|vest\w*|anniversar\w*|"
             r"of service|tenure|seniority|pto|vacation|contract|warranty|"
             r"degree program|401|tuition|lease|term of|driving record)\b")
_DEGREE = (r"\b(bachelor\w*|master\w*|b\.?s\.?c?|m\.?s\.?c?|ph\.?d\.?|"
           r"doctora\w+|degree|diploma|ged|associate'?s?|hs|undergraduate|"
           r"graduate|bsme|msme|b\.?eng|m\.?eng)\b")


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
        near = before[-90:] + ' ' + after[:130]
        starts_line = re.match(
            r'^\W*(a |an )?(minimum|min|at least|must have|requires?|over|'
            r'more than|typically|approximately|approx|\W)*( of)?\W*$',
            before, re.I) and re.match(
            r"\s?(of|in|as|with|working|design\w+|relevant|related|"
            r"professional|manag\w+|engineering|industry|direct|hands|"
            r"progressive|manufactur\w+|mechanical|minimum|required|\W*$)\b"
            r"|\W*$", after.strip(), re.I)
        if not (re.search(r"\bexp(erience|erienced|\b)", near, re.I)
                or starts_line or about_experience):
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


def _merge_alternatives(sentences):
    """Join lines that belong to one either/or requirement."""
    out = []
    for s, wish in sentences:
        if out:
            prev, prev_wish = out[-1]
            joined = (re.match(r'(and/)?or\b', s, re.I)
                      or re.search(r'\b(and/)?or[:\s-]*$', prev, re.I))
            both = (_YEARS_RE.search(s) and _YEARS_RE.search(prev)
                    and re.search(_DEGREE, s, re.I)
                    and re.search(_DEGREE, prev, re.I))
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
        either = re.search(r'\b(or|in lieu|equivalent|substitut\w*)\b',
                           re.sub(r'\bor (more|greater|above|equivalent|'
                                  r'related|similar)\b', '', s, flags=re.I),
                           re.I) or len(re.findall(_DEGREE, s, re.I)) > 1
        years = (min if either else max)(firm)
        if years[0] >= MIN_YEARS:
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
