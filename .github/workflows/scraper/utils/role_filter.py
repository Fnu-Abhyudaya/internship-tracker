"""Sorts postings into mechanical engineering, borderline and left out.

classify(title, company) returns (sheet, reason):
    MAIN        the "Internship Postings" sheet
    BORDERLINE  the "Borderline" sheet, with the reason shown on the row
    LEFT_OUT    not in the Excel

Jobs above senior level (staff, principal, lead, manager, ...) are left out
of both sheets. Only the title and the company name are used.
"""

import re

MAIN = 'main'
BORDERLINE = 'borderline'
LEFT_OUT = 'left out'

VAGUE_REASON = 'Title alone does not show how mechanical it is'
HANDS_ON_REASON = 'Hands-on or trade role'
COMMERCIAL_REASON = 'Estimating, sourcing, inspection or planning role'


def _any(patterns):
    """One case-insensitive regex that matches any of the patterns."""
    return re.compile('|'.join(patterns), re.IGNORECASE)


def _company(names):
    """Match company names from the start of a word."""
    return re.compile(r'\b(?:' + '|'.join(names) + ')', re.IGNORECASE)


def _has(pattern, text):
    return re.search(pattern, text, re.IGNORECASE)


# Companies that do mostly construction, civil or energy work
CIVIL_COMPANIES = _company([
    r'teichert', r'american bridge', r'anchor qea', r'anning', r'arcadis',
    r'ardurra', r'art constructors', r'atkinsrealis', r'azul',
    r'b and f contr', r'barton malow', r'bhc cons', r'big d', r'binkley',
    r'bmwc', r'black & veatch', r'bond brothers', r'brierley',
    r'brown and cald', r'burns & mc', r'c e floyd', r'caldwell marine',
    r'cambridge cm', r'cantos', r'cdg', r'clark ?pacific', r'clarkson',
    r'clarkwestern', r'clayco', r'cobb', r'condon', r'consigli',
    r'cv design', r'cve', r'dally', r'dpr', r'drmp', r'e l robinson',
    r'earthcore', r'ecocosm', r'elevated', r'emmaty', r'engineering express',
    r'fabcon', r'finfrock', r'fiunex', r'flatiron', r'flintco', r'framaco',
    r'graef', r'greco', r'gresham', r'hardesty', r'helix elec', r'hensel',
    r'hoh$', r'hok$', r'hyde eng', r'international management', r'isani',
    r'iteris', r'j u b', r'j5', r'jcms', r'jma', r'jps', r'kdm', r'kfi',
    r'kiewit', r'kirschner', r'kpff', r'kwame', r'lionakis', r'lochmueller',
    r'major contr', r'malcolm', r'marguerite', r'martin martin', r'matcon',
    r'matrix design', r'mckissack', r'mcn ', r'mdm', r'mid states',
    r'moffatt', r'mv eng', r'nest build', r'neel', r'neyer', r'nicholson',
    r'novak', r'oceanic', r'pattillo', r'peacock', r'pennoni', r'pinner',
    r'^plan$', r'plano', r'raba', r'railpros', r'respec', r'rick eng',
    r'rodan', r'rpm x', r'samp', r'sbi b', r'seva', r'sheladia', r'shive',
    r'signal energy', r'slsco', r'socotec', r'solar', r'southern steel',
    r'stacy', r'stanley cons', r'structural int', r'summit design',
    r'suyash', r'tiseo', r'toth', r'turner', r'tutor per', r'ulteig',
    r'uzun', r'verdantas', r'verustruct', r'volkert', r'walker cons',
    r'wall to wall', r'wessler', r'wharton', r'wood rodgers',
    r'wright pierce', r'intera', r'dominion', r'entergy', r'dte', r'ugi',
    r'nextera', r'gridstor', r'desri', r'terraform', r'transgrid',
    r'oci energy', r'pvinsight', r'pivot energy', r'tampa elec',
    r'northwest nat', r'rms energy', r'k2m', r'helix', r'howard mid',
    r'devon', r'geotech', r'ampirical', r'advanced electrical',
    r'commercial metals', r'walt', r'twining', r'fst tech', r'powerflex',
    r'strata solar', r'sustainable energy', r'skyview', r'hy tek', r'hellas',
    r'precast', r'summation tech', r'jaydu', r'ecotron', r'phasorgrid',
    r'national electrical', r'esco electric', r'pointguard', r'knapp',
    r'adb safe', r'talented',
    # Added with the Dec 29, 2026 companies
    r'thornton tom', r'tylin', r'michael baker',
    r'rummel klep', r'pape daw', r'labella',
    r'pcl constr', r'hazen and', r'shrewsberry',
    r'gannett flem', r'crawford murphy', r'goodwyn mills',
    r'peoples assoc', r'magnusson', r'modjeski',
    r'terracon', r'kimley', r'garney',
    r'penta build', r'alan plummer', r'lockwood and',
    r'nova eng', r'weston and samp', r'rycon',
    r'popli', r'dgi menard', r'ctl eng',
    r'wallace mont', r'gza geo', r'wsb$',
    r'baker concrete', r'austin comm', r'michels',
    r'ferrovial', r'black and mcd', r'labib',
    r'degenkolb', r'si engineering', r'westwood prof',
    r'middlesex', r'greenman', r'benesch',
    r'john a martin', r'hvj', r'chasse',
    r'graycor', r'coughlin', r'cbg build',
    r'buro', r'timmons', r'preston pipe',
    r'weaver cons', r'atlas tech', r'professional service ind',
    r'professional serv', r'biggs card', r'severud',
    r'skanska', r'cumming man', r'mesa assoc',
    r'accura eng', r'morris shea', r'allana',
    r'rockford$', r'garver', r'drill tech',
    r'english const', r'geocal', r'gestra',
    r'terracon', r'sherwood des', r'wood patel',
    r'dubois and', r'patel gr', r'saiful',
    r'holcim', r'cemex', r'calportland',
    r'carmeuse', r'veolia',
])

# Companies that do mostly electronics, chips or software
CHIP_COMPANIES = _company([
    r'advantest', r'teradyne', r'qualcomm', r'renesas', r'infineon',
    r'skyworks', r'omnivis', r'^onto', r'solidigm', r'kioxia',
    r'lam research', r'applied materials', r'headway', r'seagate',
    r'western dig', r'diamond found', r'atomic semi', r'credo', r'eliyan',
    r'edgeq', r'etched', r'cerebras', r'chipletz', r'ricursive', r'sifive',
    r'tachyum', r'quadric', r'nuvacore', r'matx', r'normal comp',
    r'neurophos', r'quantalrf', r'rami', r'saaz', r'synqor', r'openai',
    r'microsoft', r'amazon', r'snap ', r'capgemini', r'extreme net',
    r'drivenets', r'ixsystems', r'datadirect', r'gigamon', r'arista',
    r'lambda', r'coreweave', r'fluidstack', r'crusoe', r'hewlett',
    r'super micro', r'penguin', r'jabil', r'celestica', r'plexus', r'unigen',
    r'netgear', r'td syn', r'idemia', r'ellkay', r'disney', r'dolby',
    r'osi eng', r'beta eight', r'jvm', r'hexmodal', r'homebot', r'sesame',
    r'triumph', r'tools for', r'linq', r'lingra', r'intergraph', r'naes sys',
    r'belden', r'parallel w', r'morse micro', r'taara', r'spot ai', r'coram',
    r'canoga', r'echostar', r'nextnav', r'rosaic', r'upscale', r'zerorisc',
    r'gamma', r'basic sol', r'deft', r'oratomic', r'qolab', r'rigetti',
    r'atom comp', r'ensurge', r'everspin', r't1 energy', r'bila', r'euv',
    r'substrate', r'knowles', r'lightera', r'corning', r'lightship',
    r'leoni', r'codeworkx', r'perfectvips', r'dg matrix', r'powerlattice',
    r'gridware', r'gridcare', r'heron', r'epc power', r'xp power',
    r'giga energy', r'trystar', r'tae power', r'aclara', r'molex',
    r'rec sil', r'mersen', r'eridu', r'ess metron', r'axonne',
    r'applied int', r'venti', r'waabi', r'tensor', r'ibase', r'beyondsoft',
    r'cesium', r'eurofins', r'aumovio', r'adapt tech', r'mount thor',
    r'meter$', r'ledget', r'stormentum', r'luminator', r'dell', r'bodor',
    r'subcom', r'wood rod',
    # Added with the Dec 29, 2026 companies
    r'calix', r'psemi', r'ambarella',
    r'allegro micro', r'lattice', r'silicon lab',
    r'diodes', r'ruckus', r'arris',
    r'commscope', r'ericsson', r'achronix',
    r'innogrit', r'macom', r'silc tech',
    r'phison', r'impinj', r'alif semi',
    r'xiaopeng', r'corsair', r'harmonic',
    r'blackberry', r'skylo', r'airspan',
    r'mimosa', r'ionq', r'zhone',
    r'digi$', r'vecima', r'inlighten',
    r'mueon', r'avnet',
])

# Companies that do mostly pharma, food, chemicals, materials or batteries
PROCESS_COMPANIES = _company([
    r'abbvie', r'alexion', r'alvogen', r'ampac', r'biomarin', r'biosearch',
    r'catalent', r'cellares', r'civica', r'coulter v', r'daiichi',
    r'genentech', r'grail', r'integris', r'legend', r'merck', r'medpharm',
    r'neurona', r'precigen', r'prolific', r'scien.*pharm', r'staq',
    r'terrestrial', r'tolmar', r'transpire', r'vertex', r'halocarbon',
    r'insitro', r'guerbet', r'organogenesis', r'biotissue', r'thermo',
    r'danaher', r'roche\b', r'idexx', r'perrigo', r'hershey', r'chobani',
    r'ferrara', r'dreyer', r'glanbia', r'milk', r'hilmar', r'lactalis',
    r'leprino', r'melaleuca', r'niagara bottling', r'pittston', r'sara lee',
    r'sauer', r'simmons', r'steuben', r'sugar', r'torre', r'tortilla',
    r'foodmatch', r'fpl', r'innophos', r'formosa', r'eastman', r'basf',
    r'arkema', r'arclin', r'hexion', r'ingredion', r'nutrien', r'stepan',
    r'syngenta', r'w r grace', r'wilbur', r'vantage spec', r'chevron',
    r'phillips 66', r'hf sincl', r'calumet', r'newmarket', r'exxon', r'ppg',
    r'sherwin', r'polysc', r'tidal', r'mycone', r'w m barr', r'sumitomo',
    r'red star', r'pim ', r'bridgetown', r'j r sim', r'mccain', r'koch',
    r'veralto', r'gradiant', r'aquatech', r'smith and burg', r'mcafee',
    r'novetus', r'domtar', r'greenpac', r'lanzatech', r'altria', r'sepion',
    r'epia', r'asarco', r'freeport', r'south32', r'mesabi', r'sk battery',
    r'amprius', r'anthro', r'nyobolt', r'our next', r'battery sol', r'sila',
    r'charge cccv', r'voya energy', r'form energy',
    r'bekaert', r'textiles',
    # Added with the Dec 29, 2026 companies
    r'nivagen', r'august bio', r'veranova',
    r'corden', r'exela', r'agc bio',
    r'just evotec', r'grand river as', r'padagis',
    r'cosette', r'formulated sol', r'epic pharma',
    r'penn life', r'granules', r'brio pharma',
    r'ascendia', r'zydus', r'viatris',
    r'mylan', r'haleon', r'unilever',
    r'procter', r'mondelez', r'diageo',
    r'nestle', r'constellation brands', r'sargento', r'johnsonville',
    r'mckee', r'mccormick', r'ocean spray',
    r'kings haw', r'barry calle', r'darling',
    r'green plains', r'novozymes', r'evonik',
    r'solenis', r'dow chem', r'linde',
    r'air products', r'nalco', r'johnson matthey',
    r'syensqo', r'omya', r'wacker',
    r'sabic', r'ineos', r'lsb ind',
    r'cf ind', r'univar', r'nouryon',
    r'schwan', r'swisher', r'roquette',
    r'molson', r'abbott', r'fagron',
])

# Companies whose "structural" jobs are vehicle or machine structures
STRUCTURES_COMPANIES = _company([
    r'shield ai', r'regent', r'zoox', r'oshkosh', r'konecranes', r'paccar',
    r'commonwealth', r'stellantis', r'jetblue', r'hanwha', r'fmc tech',
    r'broderson', r'helion', r'rivian', r'mainspring',
])

# Plainly mechanical titles
MECHANICAL = _any([
    r'mechanical', r'maschinenbau',
])

# Any engineering or technical title. Everything else is left out
TECHNICAL = _any([
    r'engineer', r'engr', r'\beng\b', r'mechani', r'mechatron', r'hvac',
    r'thermal', r'\bcad\b', r'design', r'drafter', r'robot', r'ingenieur',
    r'ingénieur', r'ingenier', r'konstrukt', r'propulsion', r'aero',
    r'piping', r'tooling', r'mold', r'stress', r'\bfea\b', r'\bcfd\b',
    r'solidworks', r'r&d', r'product develop', r'intern\b', r'co-op',
    r'graduate', r'entry.level', r'rotational', r'development program',
    r'early career', r'structur', r'modeler', r'scientist', r'npi',
    r'industrializ', r'commissioning', r'reliab', r'manufactur', r'hardware',
    r'vehicle', r'turbine', r'hydraul', r'pump', r'weld',
])

# Words that point to another field
OTHER_FIELD = _any([
    r'software', r'firmware', r'\bfpga\b', r'\basic\b', r'\brtl\b',
    r'silicon', r'\bsoc\b', r'\bcpu\b', r'\bgpu\b', r'analog',
    r'mixed.signal', r'\brf\b', r'\brfic\b', r'\bic\b', r'physical design',
    r'network', r'cyber', r'security', r'cloud', r'full.?stack',
    r'front.?end', r'back.?end', r'devops',
    r'data (engineer|scien|cent\w+ (elec|network))', r'machine learning',
    r'\bml\b', r'\bllm',
    r'\bai (engineer|agent|research|product|platform|systems|automation|infra)',
    r'deployed', r'embedded', r'\bbim\b.*electr', r'electrical', r'elektr',
    r'electronics?\b(?!.*(mechanical|packaging))', r'high voltage',
    r'substation', r'transmission', r'distribution eng', r'scada',
    r'instrumentation', r'civil', r'bridge', r'roadway', r'highway',
    r'traffic', r'transportation', r'geotech', r'wastewater', r'water',
    r'stormwater', r'drainage', r'waterfront', r'municipal', r'land ',
    r'surve[yi]', r'environmental', r'geolog', r'reservoir', r'petroleum',
    r'drilling', r'clinical', r'medical (science|director|affairs|writer)',
    r'regulatory', r'chemi', r'biolog', r'bioprocess', r'biosta',
    r'formulation', r'pharma', r'oncolog', r'toxicol', r'assay', r'\bdrug\b',
    r'account (exec|manager)', r'sales', r'marketing', r'recruit',
    r'counsel', r'financ', r'nurse', r'\bux\b', r'\bui\b', r'graphic',
    r'interior', r'fashion', r'apparel', r'instructional',
    r'user experience', r'web ', r'operator', r'assembler', r'\bwelder\b',
    r'machinist', r'mechanic\b', r'laborer', r'helper', r'janitor',
    r'driver', r'technician', r'foreman', r'superintendent', r'journeyman',
    r'apprentic', r'ausbild', r'estimator', r'sourcing', r'buyer',
    r'verification engineer', r'\bdft\b', r'wireless', r'modem',
    r'signal integrity', r'power integrity', r'layout', r'photonic',
    r'site reliability', r'salesforce', r'\bsap\b', r'\berp\b',
    r'solutions? architect', r'audio', r'camera', r'\bdsp\b', r'database',
    r'kernel', r'compiler', r'developer', r'game', r'animat',
    r'architectural', r'lighting', r'landscape', r'supervisor',
    r'production (associate|worker|manager)', r'warehouse', r'telecom',
    r'protection', r'relay', r'\bpcb\b', r'\bpcba\b', r'circuit', r'memory',
    r'scrum', r'information', r'\bit\b', r'video', r'content', r'learning',
    r'account', r'cost', r'litigation', r'patent',
])

# Engineering closely related to mechanical
CLOSE_FIELD = _any([
    r'thermal', r'hvac', r'\bfea\b', r'\bcfd\b', r'finite', r'stress',
    r'structural anal', r'solidworks', r'\bcreo\b', r'\bcatia\b',
    r'\bcad (design|engineer|draft|tech)', r'mechatron', r'propulsion',
    r'turbine', r'turbo', r'hydraul', r'piping', r'tooling',
    r'manufacturing eng', r'industrializ', r'machine design',
    r'packaging eng', r'robotics? (hardware|engineer|mech)', r'aerospace',
    r'aeronaut', r'airframe', r'combustion', r'fluid', r'refriger',
    r'powertrain', r'drivetrain', r'chassis', r'suspension', r'actuator',
    r'gear', r'rotating', r'valve', r'pump', r'vibration', r'optomech',
    r'opto-mech', r'\bnvh\b', r'injection mold', r'mold design',
    r'npi engineer', r'tool design',
])

# Hands-on and trade roles
HANDS_ON = _any([
    r'technician', r'\btech\b', r'assembler', r'foreman', r'superintendent',
    r'operator', r'journeyman', r'mechanic\b', r'installer', r'millwright',
    r'apprentic', r'academy', r'wireperson', r'fabricator',
    r'fabrication specialist', r'welder', r'bldg util', r'maintenance - ',
    r'mechanical supervisor', r'supervisor', r'cell (leader|manager)',
    r'assembly production', r'first line', r'insulator',
])

# Estimating, sourcing, inspection and planning roles
COMMERCIAL = _any([
    r'estimator', r'sourcing', r'commodity', r'materials manager',
    r'category', r'account manager', r'planner', r'inspector', r'qar\b',
    r'qa/qc', r'quality assurance manager', r'liaison', r'contractor',
    r'scoping', r'pre-con', r'bim coord', r'administrator', r'geomech',
    r'specialist- mechanical',
])

# Look related, but are not
NOT_CLOSE = _any([
    r'auszubild', r'ausbild', r'administrative', r'hydrology', r'airport',
    r'\bams\b', r'asic', r'analog', r'dft', r'serdes', r'developer tooling',
    r'internal tooling', r'water', r'survey', r'land dev', r'bridge',
    r'transportation', r'utility cad', r'tra cad', r'microelec', r'schüler',
    r'bioprod', r'clinical label', r'iiot', r'tele?operation',
    r'semiconductor packaging', r'advanced packaging', r'imaging',
    r'structural (cad|engineer - aero)', r'structures cad', r'apprentice',
    r'assistant structural', r'embedded', r'test engineer ii – electric',
    r'print npi', r'bert systems', r'field application',
    r'applications engineering manager', r'assembly production',
    r'system cad', r'robot learning', r'nuclear quality',
])

# Robotics and aerospace roles that are really software
ROBOT_SOFTWARE = _any([
    r'perception', r'foundation model', r'teleoperat', r'vla\b',
    r'robot learning', r'foundation', r'autonomy', r'control law',
    r'acceleration program',
])

# Related titles that do not show how mechanical the work is
CLOSE_BUT_VAGUE = _any([
    r'quality', r'thin film', r'dry etch', r'cmp ', r'plating', r'pcba',
    r'printed circuit', r'electronics', r'memory', r'switchboard', r'optic',
    r'materials planner', r'planning specialist', r'product manager',
    r'product specialist', r'product line champ', r'product support',
    r'robotics engineer', r'forward deployed', r'deploy', r'application',
    r'controls', r'systems engineer', r'hardware product pack',
    r'hardware engineering', r'wearable', r'camera', r'detector', r'coating',
    r'consumables', r'production cell', r'packaging eng',
    r'npi engineering manager', r'cad technician', r'cad designer',
    r'cad drafter', r'student',
])

# Titles without "mechanical" that are usually mechanical work
LIKELY_MECHANICAL = _any([
    r'design engineer(?!.*(control|digital|studies|cable|harness|switch|sta\b|filter design|high speed|mmu|fan|i&c))',
    r'product (design|develop\w*) (&|and|engineer)',
    r'new product dev\w* (project )?engineer', r'product development - eng',
    r'development engineer(?!.*(signal|firmware|test|obd|sensing|etch|litho|optic))',
    r'manufacturing (process|project|equipment|design|development|technology|systems|applications|maintenance|&)',
    r'engineer.{0,5}, manufacturing', r'mfg',
    r'(assembly|weld\w*|casting|die.?cast|die casting|forming|machining|stamping|paint|draw|die|molding|injection|extrusion) .*(process|engineer)',
    r'process engineer.*(cast|weld|machin|forming|rolling|biw|cnc|robot|nufactur)',
    r'weld eng', r'equipment (design|reliab)', r'machine & auto', r'boiler',
    r'energy engineer', r'building energy', r'facilities engineer',
    r'plant engineer', r'maintenance (&|and)? ?(reliability )?engineer',
    r'maintenance engineer', r'\bmep\b', r'air handling', r'chiller',
    r'air cooling', r'climate control', r'aerostruct', r'structures design',
    r'launch vehicle', r'composite', r'softgoods dev', r'crash',
    r'vehicle (dynamics|perform|system)', r'engine (integ|simul|eng)',
    r'dynamometer', r'exterior perform', r'seating', r'chassis',
    r'simulation engineer(?!.*(power sys|controls|ran|reservoir))',
    r'multi-physics', r'cryogen', r'vacuum equip', r'fatigue', r'fracture',
    r'industrial design', r'mcad', r'3d modeler', r'designer/drafter',
    r'drafter/designer', r'material handling design', r'design drafter',
    r'pressure vessel', r'bme/me', r'motor design', r'cranes',
    r'rolling mill', r'automotive engineering', r'prototype', r'repair dev',
    r'service dev\w* eng', r'die design', r'plastics', r'cnc (app|field)',
    r'fuel cycle', r'lean process', r'mechancial',
    r'project engineer.*(mechanics|hand tools|plumbing|product dev|material handling)',
    r'build engineer', r'ride dev', r'reactor', r'pyro', r'heat',
    r'r&d engineer(?!.*(cable|instrument|opc|microwave|ai ))', r'component',
])

# Vague engineering titles
VAGUE = _any([
    r'(project|process|quality|reliability|test|applications?|product|automation|equipment|industrial|production|validation|systems|hardware|field|commissioning|continuous improvement|materials|controls|robotics|development|design|r&d|sr\.?|staff|junior|associate|entry level|graduate)\b.*engineer',
    r'^engineer\b', r'engineering manager', r'drafter',
    r'development program', r'engineer (i|ii|iii|1|2)\b',
])

# ...unless one of these shows it is another field
VAGUE_OTHER_FIELD = _any([
    r'software', r'digital', r'it\b', r'linux', r'network', r'imaging field',
    r'hpc', r'cellular', r'windows', r'cloud', r'distributed', r'harness',
    r'baseband', r'infrastructure', r'soc', r'ai\b', r'chip', r'optic',
    r'mmic', r'laboratory', r'scientist', r'director', r'qa auto',
    r'qa test', r'control system', r'controls', r'cell therapy',
    r'nuclear quality', r'solar', r'structural', r'bim', r'commissioning',
    r'field service', r'radiation', r'power system', r'grid', r'firmware',
    r'sql', r'hardware (test|eng|design|valid)', r'flight test', r'rail',
    r'utility', r'human factors', r'human', r'product designer', r'electric',
    r'transformer', r'bess', r'saas', r'clinical', r'pharma', r'sterility',
    r'aseptic', r'iam', r'sensor', r'translation',
])

# General engineering titles, kept on Borderline at any company
GENERAL_TITLE = _any([
    r'\b(quality|systems?|process|project|product|production|test|testing|reliability|validation|equipment|facilities|facility|maintenance|plant|automation|industrial|field|commissioning|applications?|materials?|metallurg\w*|development|design|r&d|r & d|research|integration|hardware|controls?|continuous improvement|manufacturing|operations?|packaging|safety|simulation|modeling|sustaining|engineering|staff|associate|assistant|junior|jr\.?|senior|sr\.?|principal|lead|chief|graduate|entry.level|early career|npi|supplier|service|building|technical|program|performance|mission|flight|robotics|energy|startup)\b.*\b(engineers?|engineering|engr)\b',
    r'^engineers?\b', r'engineer.in.training',
    r'\bengineer (i|ii|iii|iv|v|\d)\b', r'engineer sr\b',
    r'\bCAD (designer|drafter)', r'\bdrafter',
])

# ...unless one of these shows it is clearly another field
SPECIFIC_OTHER_FIELD = _any([
    r'software', r'firmware', r'\bsw\b', r'full.?stack', r'front.?end',
    r'back.?end', r'devops', r'developer', r'data(base)? ', r'cyber',
    r'security', r'cloud', r'network', r'linux', r'windows', r'vmware',
    r'\bhpc\b', r'site reliability', r'\biaas\b', r'infrastructure',
    r'\bit\b', r'\bai\b', r'\bml\b', r'\bllm', r'agentic',
    r'machine learning', r'artificial',
    r'digital (design|hardware|ic|test|serv)', r'digital', r'\bot\b',
    r'ignition', r'servicenow', r'salesforce', r'\bsap\b', r'\berp\b',
    r'\bmes\b', r'saas', r'enterprise', r'compute systems', r'distributed',
    r'solutions? engineer', r'deployed', r'productivity', r'\bqa\b', r'sqa',
    r'deployment', r'perception', r'foundation', r'autonomy', r'teleop',
    r'robot learning', r'behaviou?r', r'\bgtm\b', r'unified comms',
    r'platform engineer', r'platform systems', r'feature',
    r'intelligence engineer', r'configuration engineer', r'language',
    r'translation', r'quant\b', r'\basic\b', r'\bfpga\b', r'\brtl\b',
    r'silicon', r'\bsoc\b', r'\bcpu\b', r'\bgpu\b', r'\bic\b', r'\bip\b',
    r'\bdft\b', r'\bsta\b', r'physical design', r'physical security',
    r'analog', r'mixed.signal', r'\brf\b', r'rfic', r'mmic', r'\bdsp\b',
    r'\bphy\b', r'\bddr', r'serdes', r'cache', r'\bmmu\b', r'chip', r'logic',
    r'verification', r'emulation', r'bluespec', r'debug', r'interconnect',
    r'memory', r'\bnand\b', r'dram', r'\bopc\b', r'pixel', r'baseband',
    r'antenna', r'wireless', r'modem', r'cellular', r'5g', r'o-ran',
    r'\bran\b', r'e911', r'\bemc\b', r'\bemi\b', r'oscillator', r'signal',
    r'photonic', r'optical', r'optics', r'laser', r'camera', r'audio',
    r'speaker', r'imaging', r'lidar', r'sensor', r'board', r'\bpcb',
    r'circuit', r'layout', r'package (design|layout)', r'filter design',
    r'semiconductor', r'wafer', r'litho', r'\betch', r'\bcmp\b',
    r'deposition', r'diffusion', r'metalliz', r'thin.?film', r'sputter',
    r'tgv', r'die\b.*attach', r'snapchat', r'display', r'quantum',
    r'microelec', r'\bate\b', r'test cell', r'microwave', r'radiation',
    r'electr', r'high.voltage', r'substation', r'transmission',
    r'distribution', r'\brelay', r'scada', r'\bplc\b', r'\bdcs\b',
    r'delta v', r'instrument', r'\bi&c', r'\bi/e\b', r'\bp&c', r'protection',
    r'power (system|deliv|module|conv|distr|supply|grid|validation|product|semi)',
    r'\bpower engineer', r'\bgrid', r'\bder\b', r'inverter', r'switch',
    r'transformer', r'solar', r'\bpv\b', r'bess', r'battery', r'renewable',
    r'\bevse', r'harness', r'cable', r'catenary', r'cantenary', r'\becu\b',
    r'\be/e\b', r'embedded', r'adas', r'\bbms\b', r'avionics', r'sspa',
    r'comsec', r'load integration', r'resident', r'civil', r'bridge',
    r'roadway', r'highway', r'traffic', r'transport', r'geotech', r'waste',
    r'water', r'storm', r'drainage', r'marine struct', r'coastal',
    r'municipal', r'\bland\b', r'survey', r'environmental', r'geolog',
    r'hydro', r'reservoir', r'petroleum', r'drill', r'mining', r'mine\b',
    r'tunnel', r'structur', r'rebar', r'precast', r'site develop',
    r'overhead', r'track', r'\brail', r'load rating', r'\bcei\b', r'\bsue\b',
    r'stream', r'dams?\b', r'aviation', r'airport', r'envelope',
    r'restoration', r'diver\b', r'utility', r'utilities', r'conveyance',
    r'air quality', r'detailer', r'post-tension', r'formwork',
    r'site finish', r'station finish', r'architect', r'telecom', r'urban',
    r'real estate', r'sports & ent', r'building market', r'multifam',
    r'prefab', r'\bvdc\b', r'\bbim\b', r'landscape', r'clinical',
    r'medical (science|imaging)', r'surg', r'biolog',
    r'bio(process|pharma|react|prod|therap|analyt|scien)', r'pharma',
    r'drug', r'cell (therapy|line)', r'viral', r'vaccine', r'mrna', r'dna',
    r'peptide', r'steril', r'asept', r'downstream', r'upstream', r'chem',
    r'formulation', r'assay', r'lcms', r'\bapi\b', r'\bcqv\b', r'\bmsat\b',
    r'ms&t', r'oncolog', r'commissioning, qual', r'cleaning', r'food',
    r'sauce', r'vitamin', r'purif', r'sequenc', r'\blab(oratory)?\b',
    r'operator', r'technician', r'\btech\b', r'supervisor', r'assembler',
    r'welder\b', r'machinist', r'mechanic\b', r'labor', r'apprentic',
    r'ausbild', r'auszubild', r'schüler', r'foreman', r'superintendent',
    r'stationary', r'operating engineer', r'passenger', r'sales', r'account',
    r'marketing', r'recruit', r'talent', r'financ', r'\bfp&a', r'counsel',
    r'cost', r'estimat', r'pricing', r'sourcing', r'buyer',
    r'product (manager|designer|owner)', r'program manager',
    r'project manager', r'project controls', r'project safety',
    r'technical product', r'scientist', r'analyst', r'coordinator',
    r'administrat', r'\basst project', r'assistant 20', r'housing', r'scrum',
    r'trainer', r'liaison', r'hygien', r'instructor', r'teacher', r'game',
    r'sound', r'video', r'web\b', r'fashion', r'apparel', r'lighting',
    r'graphic', r'theat', r'event', r'mechanically', r'geomech',
    r'manufacturing team', r'locomotive', r'train(ee)?\b.*pass',
])

# General titles the two lists above would miss
GENERAL_EXTRA = _any([
    r'^new model engineer', r'^rotational engineer',
    r'^new grad - engineering', r'supplier development engineer- structures',
    r'product designer, physical eng', r'for hybrid evtol',
    r'carbon capture', r'kiewit power engineering$', r'^talented project',
    r'^support engineer, assoc', r'^engineering associate$',
    r'^process/productivity', r'^estimation engineer',
])

# Titles the two lists above would wrongly let through
GENERAL_NEVER = _any([
    r'ams cad', r'f/w', r'\bpos\b', r'operating systems', r'\bbsp\b',
    r'high-speed hardware', r'\biam\b', r'power device', r'\brtu\b',
    r'\bbert\b', r'iiot', r'control law', r'ruckus', r'informatics',
    r'\bpol\b', r'administrative', r'unit test', r'stationary',
])


# ===== SENIORITY =====
# Always above senior
ABOVE_SENIOR = _any([
    r'\b(managers?|mgr|managing|director|head of|vice president|vp|chief|'
    r'distinguished|executive|supervisor|superintendent|foreman|leader|'
    r'sme|expert)\b',
    r'^senior staff', r'^sr\.? staff',
])
# Above senior, unless the title is a range that includes senior or below
ABOVE_SENIOR_WORD = _any([r'\b(principal|prin|stf|lead)\b'])
_UPPER = r'(staff|principal|lead|sr\.? staff|sr\.? lead|senior lead)'
RANGE_WITH_SENIOR = _any([
    r'\b(senior|sr\.?) ?(/|-| or | to |, ) ?' + _UPPER
    + r'\b(?! engineer, |ing)',
    r'\blead / senior\b', r'/ lead$',
    r'\bsenior engineer, staff engineer', r'senior, principal\)',
    r'engineer i - ' + _UPPER, r'engineer, i - sr lead',
    r'sr-sr staff', r'senior to staff',
])
# "Staff" here is not a seniority level
STAFF_NOT_A_LEVEL = _any([
    r'member of technical staff', r'associate staff member'])
# At these firms a "staff engineer" ranks below senior
JUNIOR_STAFF_COMPANIES = _company([
    r'black & veatch', r'burns & mc', r'pennoni', r'brindley', r'formosa'])
# Grades 5 and up. Grade 4 / IV is kept: it is often about senior level
HIGH_GRADE = _any([r'^05 -', r'\b(engineer|designer) ([5-9]|v|vi)\b'])


def is_above_senior(title, company=''):
    """True for staff, principal, lead, manager and higher roles."""
    title = _clean(title)
    if ABOVE_SENIOR.search(title):
        return True
    if RANGE_WITH_SENIOR.search(title):
        return False
    if ABOVE_SENIOR_WORD.search(title) or HIGH_GRADE.search(title):
        return True
    return bool(
        _has(r'\bstaff\b', STAFF_NOT_A_LEVEL.sub('', title))
        and not JUNIOR_STAFF_COMPANIES.search(company or ''))


def _clean(text):
    return re.sub(r'\s+', ' ', str(text or '')).strip()


def classify(title, company=''):
    """Return (sheet, reason) for one posting."""
    title, company = _clean(title), _clean(company)
    if is_above_senior(title, company):
        return LEFT_OUT, ''
    sheet, reason = _classify_field(title, company)
    if sheet == LEFT_OUT:
        reason = _general_title_reason(title, company)
        if reason:
            return BORDERLINE, reason
    return sheet, reason


def _general_title_reason(title, company):
    """Why a general engineering title is borderline ('' if it is not one)."""
    if GENERAL_NEVER.search(title):
        return ''
    extra = (GENERAL_EXTRA.search(title)
             and not _has(r'structural|i&c', title))
    if not extra and (not GENERAL_TITLE.search(title)
                      or SPECIFIC_OTHER_FIELD.search(title)):
        return ''
    if CIVIL_COMPANIES.search(company):
        why = 'the company does mostly construction, civil or energy work'
    elif CHIP_COMPANIES.search(company):
        why = 'the company does mostly electronics, chips or software'
    elif PROCESS_COMPANIES.search(company):
        why = ('the company does mostly pharma, food, chemicals, '
               'materials or batteries')
    elif not extra and _has(r'\bprocess\b', title):
        why = 'process work may not be mechanical'
    elif not extra and _has(r'\bsystems?\b', title):
        why = 'systems work is often electrical or software'
    else:
        why = 'the title does not say which kind of engineering'
    return 'General engineering title: ' + why


def _classify_field(title, company):
    """Sort by field of work only, ignoring seniority."""
    if MECHANICAL.search(title):
        return _classify_mechanical(title)
    if not TECHNICAL.search(title):
        return LEFT_OUT, ''
    if _has(r'hvac systems? eng|vehicle dynamics|vehicle performance|'
            r'equipment engineer - high voltage battery', title):
        return MAIN, ''
    if _has(r'equipment reliability engineer', title):
        return BORDERLINE, VAGUE_REASON
    if (_has(r'systems engineer(?!.*(climate|vehicle))|systems integration|'
             r'systems? test|systems validation|systems verif|'
             r'test automation|comsec|architect|technical support engineer|'
             r'early career systems', title)
            and not _has(r'manufacturing systems|process systems|thermal|'
                         r'vehicle systems engineer', title)):
        return LEFT_OUT, ''

    other, close = OTHER_FIELD.search(title), CLOSE_FIELD.search(title)
    if close:
        return _classify_close(title, mixed=bool(other))
    if other:
        return LEFT_OUT, ''
    return _classify_unclear(title, company)


def _classify_mechanical(title):
    """Titles that say "mechanical"."""
    if _has(r'pcb/|account manager|geomech|mechanically inclined', title):
        return LEFT_OUT, ''
    if _has(r'maintenance specialist|installation lead', title):
        return BORDERLINE, HANDS_ON_REASON
    if _has(r'design(er)? (technician|specialist)|piping designer|'
            r'cad design|engineering technician|hvac designer', title):
        return MAIN, ''
    if HANDS_ON.search(title):
        return BORDERLINE, HANDS_ON_REASON
    if COMMERCIAL.search(title):
        return BORDERLINE, COMMERCIAL_REASON
    return MAIN, ''


def _classify_close(title, mixed):
    """Manufacturing, thermal, HVAC, piping, tooling, robotics and similar.
    mixed: the title also has a word from another field."""
    if NOT_CLOSE.search(title) or ROBOT_SOFTWARE.search(title):
        return LEFT_OUT, ''
    if mixed and _has(r'^technician- manuf|test technician', title):
        return LEFT_OUT, ''
    if mixed and not _has(
            r'thermal|vibration|'
            r'manufacturing engineer(?!ing tech)(?!.*technician)|'
            r'manufacturing engineering$|student|cad techn|wearable', title):
        return LEFT_OUT, ''
    if (_has(r'thermal|student.*manufact|manufact.*student', title)
            and not _has(r'product manager', title)):
        return MAIN, ''
    if _has(r'hvac|piping design', title):
        return MAIN, ''
    if not CLOSE_BUT_VAGUE.search(title):
        return MAIN, ''
    if (not mixed
            and _has(r'manufacturing engineer|hydraul|mechatron|tooling|'
                     r'machine design|valve|pump|turbine|fluid', title)
            and not _has(r'quality|thin film|dry etch|cmp|plating|optic|'
                         r'planner|product manager|memory|switchb|detector',
                         title)):
        return MAIN, ''
    return BORDERLINE, VAGUE_REASON


def _classify_unclear(title, company):
    """Engineering titles that name no field, so the company matters too."""
    other_company = (CIVIL_COMPANIES.search(company)
                     or CHIP_COMPANIES.search(company)
                     or PROCESS_COMPANIES.search(company))
    if (_has(r'renewable energy engineering|infrastructure|controls? design|'
             r'ai r&d|thin film process|rebar|formwork|unified comms|\badas\b|'
             r'gtm |sqa |commercial leadership|battery systems|post-tension|'
             r'structural \(greenville|brand experience|quote assoc|detailer',
             title)
            or _has(r'^(acuative|crestron|igt$|teledyne lecroy|thomas elec|'
                    r'arrow elec|ws audiology)', company)):
        return LEFT_OUT, ''
    if (not other_company and _has(r'engineer', title)
            and _has(r'\(EE\d+\)|obd|test dev|semiconductors|iot|'
                     r'supplier (quality|dev)|human robot|battery model',
                     title)
            and not _has(r'structures|motors|shaft|software|digital|'
                         r'scientist|solar|linux|optic', title)):
        return BORDERLINE, VAGUE_REASON
    if _has(r'development program - (weld|factory eng)', title):
        return MAIN, ''
    if NOT_CLOSE.search(title):
        return LEFT_OUT, ''
    if _has(r'\bstructur', title):
        if (not _has(r'product specialist', title)
                and (STRUCTURES_COMPANIES.search(company)
                     or _has(r'aero|launch|cae|'
                             r'consulting engineer - structural eng', title))):
            return MAIN, ''
        return LEFT_OUT, ''
    if _has(r'computed radio|inspector|program manager|trainer|'
            r'product designer', title):
        return LEFT_OUT, ''

    # Strongly mechanical wording counts at any company
    strong = _has(
        r'thermal|cooling|chiller|vacuum equip|die.?cast|die casting|weld|'
        r'boiler|aerostruct|launch vehicle|crash|seating|motor design|'
        r'cranes|mechancial|plumbing|\bmep\b|energy engineer|'
        r'building energy|air handling|cryogen|injection|molding|fracture|'
        r'fuel cycle', title)
    if (LIKELY_MECHANICAL.search(title) and (strong or not other_company)
            and not _has(
                r'software|digital|optic|linux|physics modeling|ran |chip|'
                r'signal|sales|scientist|adas|avionic|solar|cell |electrode|'
                r'analytic|silicon|hvdc|site dev|switchboard|high-speed|'
                r'hardware des|oscillator|antenna|interconnect|'
                r'electric line|wire|harness|evse|e/e|usability|bsp|sensor',
                title)):
        return MAIN, ''
    if other_company:
        if (_has(r'(equipment|facilities|maintenance|plant) engineer|'
                 r'^(senior |sr\.? )?reliability engineer|'
                 r'product (design|development) engineer|'
                 r'manufacturing (process|equipment|project) engineer|'
                 r'r&d engineer|'
                 r'(packaging|equipment) (design|development) engineer',
                 title)
                and not _has(r'software|memory|cell therapy|electr|digital|'
                             r'\bai\b|automation eng', title)):
            return BORDERLINE, VAGUE_REASON
        return LEFT_OUT, ''
    if VAGUE.search(title) and not VAGUE_OTHER_FIELD.search(title):
        return BORDERLINE, VAGUE_REASON
    return LEFT_OUT, ''
