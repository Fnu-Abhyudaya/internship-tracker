"""Configuration for all company career page scrapers."""

import random
from typing import List
from .base_scraper import BaseScraper
from .workday_scraper import WorkdayScraper
from .greenhouse_scraper import GreenhouseScraper
from .oracle_scraper import OracleHCMScraper
from .icims_scraper import ICIMSScraper
from .taleo_scraper import TaleoScraper
from .generic_scraper import GenericHTMLScraper, AshbyScraper
from .playwright_scraper import PlaywrightScraper
from .successfactors_scraper import SuccessFactorsScraper
from .adp_scraper import ADPScraper
from .feed_scrapers import (
    PhenomScraper, UKGReadyScraper, PaycorScraper, HeadingListScraper,
    EightfoldScraper, DirectEmployersScraper, SuccessFactorsApiScraper,
    KnorrBremseScraper, LeverScraper, SmartRecruitersScraper,
    StellantisScraper, KochScraper, LenovoScraper, GoogleScraper,
    MetaScraper, SLBScraper
)
from .page_list_scraper import PageListScraper
from . import board_scrapers
from .h1b_employers import ALL_TABLES as H1B_TABLES


def get_all_scrapers() -> List[BaseScraper]:
    scrapers = []

    # ===== WORKDAY =====
    workday_configs = [
        {'company': 'Stanley Black & Decker',
         'url': 'https://sbdinc.wd1.myworkdayjobs.com/Stanley_Black_Decker_Career_Site'},
        {'company': 'Bose',
         'url': 'https://boseallaboutme.wd503.myworkdayjobs.com/en-US/Bose_Careers'},
        {'company': 'Hargrove EPC',
         'url': 'https://hargroveepc.wd12.myworkdayjobs.com/Hargrove_Careers'},
        {'company': 'NVIDIA',
         'url': 'https://nvidia.wd5.myworkdayjobs.com/NVIDIAExternalCareerSite'},
        {'company': 'Xylem',
         'url': 'https://xylem.wd5.myworkdayjobs.com/en-US/xylem-careers'},
        {'company': 'Nidec',
         'url': 'https://nidec.wd1.myworkdayjobs.com/en-US/Nidec'},
        {'company': 'ResMed',
         'url': 'https://resmed.wd3.myworkdayjobs.com/en-US/ResMed_External_Careers'},
        {'company': 'Taylor',
         'url': 'https://taylor.wd1.myworkdayjobs.com/en-US/External'},
        {'company': 'Terex',
         'url': 'https://terex.wd1.myworkdayjobs.com/terexcareers'},
        {'company': 'STV Inc',
         'url': 'https://stvinc.wd5.myworkdayjobs.com/en-US/stv'},
        {'company': 'Calista/Yulista',
         'url': 'https://calistacorp.wd1.myworkdayjobs.com/Yulista'},
        {'company': 'Insulet',
         'url': 'https://insulet.wd5.myworkdayjobs.com/insuletcareers'},
        {'company': 'Fresenius Medical Care',
         'url': 'https://freseniusmedicalcare.wd3.myworkdayjobs.com/fme'},
        {'company': 'ProMach',
         'url': 'https://promachbuilt.wd108.myworkdayjobs.com/promach'},
        # ----- Added Dec 2026 from the USCIS H-1B employer list -----
        {'company': 'Intel',
         'url': 'https://intel.wd1.myworkdayjobs.com/External'},
        {'company': 'General Motors',
         'url': 'https://generalmotors.wd5.myworkdayjobs.com/Careers_GM'},
        {'company': 'Micron',
         'url': 'https://micron.wd1.myworkdayjobs.com/External'},
        {'company': 'Caterpillar',
         'url': 'https://cat.wd5.myworkdayjobs.com/CaterpillarCareers'},
        {'company': 'Medtronic',
         'url': 'https://medtronic.wd1.myworkdayjobs.com/MedtronicCareers'},
        {'company': 'Marvell',
         'url': 'https://marvell.wd1.myworkdayjobs.com/MarvellCareers'},
        {'company': 'KLA',
         'url': 'https://kla.wd1.myworkdayjobs.com/Search'},
        {'company': 'Abbott',
         'url': 'https://abbott.wd5.myworkdayjobs.com/abbottcareers'},
        {'company': 'Analog Devices',
         'url': 'https://analogdevices.wd1.myworkdayjobs.com/External'},
        {'company': 'Hitachi',
         'url': 'https://hitachi.wd1.myworkdayjobs.com/hitachi'},
        {'company': 'HP',
         'url': 'https://hp.wd5.myworkdayjobs.com/ExternalCareerSite'},
        {'company': 'Motorola Solutions',
         'url': 'https://motorolasolutions.wd5.myworkdayjobs.com/Careers'},
        {'company': 'Aptiv',
         'url': 'https://aptiv.wd5.myworkdayjobs.com/APTIV_CAREERS'},
        {'company': 'Broadcom',
         'url': 'https://broadcom.wd1.myworkdayjobs.com/External_Career'},
        {'company': 'Magna',
         'url': 'https://magna.wd3.myworkdayjobs.com/Magna'},
        {'company': 'Danaher',
         'url': 'https://danaher.wd1.myworkdayjobs.com/DanaherJobs'},
        {'company': 'ABB',
         'url': 'https://abb.wd3.myworkdayjobs.com/External_Career_Page'},
        {'company': 'GlobalFoundries',
         'url': 'https://globalfoundries.wd1.myworkdayjobs.com/External'},
        {'company': 'Illumina',
         'url': 'https://illumina.wd1.myworkdayjobs.com/illumina-careers'},
        {'company': 'GE Vernova',
         'url': 'https://gevernova.wd5.myworkdayjobs.com/Vernova_ExternalSite'},
        {'company': 'Johnson Controls',
         'url': 'https://jci.wd5.myworkdayjobs.com/JCI'},
        {'company': 'BorgWarner',
         'url': 'https://borgwarner.wd5.myworkdayjobs.com/BorgWarner_Careers'},
        {'company': 'Jabil',
         'url': 'https://jabil.wd5.myworkdayjobs.com/Jabil_Careers'},
        {'company': 'Alcon',
         'url': 'https://alcon.wd5.myworkdayjobs.com/careers_alcon'},
        {'company': 'Flex',
         'url': 'https://flextronics.wd1.myworkdayjobs.com/Careers'},
        {'company': 'Stryker',
         'url': 'https://stryker.wd1.myworkdayjobs.com/StrykerCareers'},
        {'company': 'GE HealthCare',
         'url': 'https://gehc.wd5.myworkdayjobs.com/GEHC_ExternalSite'},
        {'company': 'Rockwell Automation',
         'url': 'https://rockwellautomation.wd1.myworkdayjobs.com/External_Rockwell_Automation'},
        {'company': 'Dexcom',
         'url': 'https://dexcom.wd1.myworkdayjobs.com/Dexcom'},
        {'company': 'Trimble',
         'url': 'https://trimble.wd1.myworkdayjobs.com/TrimbleCareers'},
        {'company': 'Philips',
         'url': 'https://philips.wd3.myworkdayjobs.com/jobs-and-careers'},
        {'company': 'Edwards Lifesciences',
         'url': 'https://edwards.wd5.myworkdayjobs.com/EdwardsCareers'},
        {'company': 'Entegris',
         'url': 'https://entegris.wd1.myworkdayjobs.com/EntegrisCareers'},
        {'company': '3M',
         'url': 'https://3m.wd1.myworkdayjobs.com/Search'},
        {'company': 'Agilent',
         'url': 'https://agilent.wd5.myworkdayjobs.com/Agilent_Careers'},
        {'company': 'Flowserve',
         'url': 'https://flowserve.wd1.myworkdayjobs.com/applied'},
        {'company': 'Sensata',
         'url': 'https://sensata.wd1.myworkdayjobs.com/Sensata-Careers'},
        {'company': 'Baxter',
         'url': 'https://baxter.wd1.myworkdayjobs.com/baxter'},
        {'company': 'Carrier',
         'url': 'https://carrier.wd5.myworkdayjobs.com/jobs'},
        {'company': 'Samsung',
         'url': 'https://sec.wd3.myworkdayjobs.com/Samsung_Careers'},
        {'company': 'Dematic',
         'url': 'https://kiongroup.wd3.myworkdayjobs.com/KION_SCS'},
        {'company': 'Valeo',
         'url': 'https://valeo.wd3.myworkdayjobs.com/valeo_jobs'},
        {'company': 'Bloom Energy',
         'url': 'https://bloomenergy.wd1.myworkdayjobs.com/BloomEnergyCareers'},
    ]
    for cfg in workday_configs:
        scrapers.append(WorkdayScraper(
            company_name=cfg['company'], base_url=cfg['url']
        ))

    # ===== GREENHOUSE =====
    greenhouse_configs = [
        {'company': 'SharkNinja', 'token': 'sharkninjaoperatingllc'},
        {'company': 'Axon', 'token': 'axon'},
        {'company': 'Neuralink', 'token': 'neuralink'},
        {'company': 'Scout Motors', 'token': 'scoutmotors'},
        {'company': 'DLR Group', 'token': 'dlrgroup'},
        {'company': 'Rugged Robotics', 'token': 'ruggedrobotics'},
        {'company': 'Salient Motion', 'token': 'salientmotion'},
        {'company': 'Amperesand', 'token': 'amperesand'},
        {'company': 'Figure', 'token': 'figureai'},
        {'company': 'DMC Engineering', 'token': 'dmcengineering'},
        {'company': 'Vast', 'token': 'vast'},
        {'company': 'Zipline', 'token': 'flyzipline'},
        # BlackSea Technologies' jobs are now posted by AEVEX
        {'company': 'BlackSea Technologies (AEVEX)',
         'token': 'aevexaerospace'},
        # ----- Added Dec 2026 from the USCIS H-1B employer list -----
        {'company': 'Lucid Motors', 'token': 'lucidmotors'},
        {'company': 'Waymo', 'token': 'waymo'},
        {'company': 'CoreWeave', 'token': 'coreweave'},
        {'company': 'Archer Aviation', 'token': 'archer56'},
        {'company': 'Astera Labs', 'token': 'asteralabs'},
        {'company': 'Samsara', 'token': 'samsara'},
        {'company': 'Tenstorrent', 'token': 'tenstorrent'},
        {'company': 'Harbinger Motors', 'token': 'harbingermotors'},
        {'company': 'Redwood Materials', 'token': 'redwoodmaterials'},
        {'company': 'Apptronik', 'token': 'apptronik'},
        {'company': 'Kodiak', 'token': 'kodiak'},
        {'company': 'Path Robotics', 'token': 'pathrobotics'},
        {'company': 'Nimble Robotics', 'token': 'nimblerobotics'},
        {'company': 'Sila Nanotechnologies', 'token': 'silananotechnologies'},
        {'company': 'Wing', 'token': 'wing'},
        {'company': 'Lightmatter', 'token': 'lightmatter'},
        {'company': 'CelLink', 'token': 'cellink'},
        {'company': 'Peak Energy', 'token': 'peakenergy'},
        {'company': 'Xometry', 'token': 'xometry'},
        {'company': 'Arc Boat Company', 'token': 'arcboatcompany'},
        {'company': 'Antora Energy', 'token': 'antora'},
    ]
    for cfg in greenhouse_configs:
        scrapers.append(GreenhouseScraper(
            company_name=cfg['company'],
            base_url=f"https://job-boards.greenhouse.io/{cfg['token']}",
            board_token=cfg['token'],
        ))

    # ===== ORACLE HCM =====
    oracle_configs = [
        {'company': 'Ford',
         'url': 'https://efds.fa.em5.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs'},
        {'company': 'Nokia',
         'url': 'https://fa-evmr-saasfaprod1.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs'},
        {'company': 'Centrus Energy',
         'url': 'https://eese.fa.us8.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CentrusEnergyCareers/jobs'},
        {'company': 'EPTA Refrigeration',
         'url': 'https://fa-eukp-saasfaprod1.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs'},
        {'company': 'Vertiv',
         'url': 'https://egup.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX/jobs'},
        {'company': 'Amneal',
         'url': 'https://hcfa.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX/jobs'},
        {'company': 'Wells Enterprises',
         'url': 'https://hcsb.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs'},
        {'company': 'Mycronic',
         'url': 'https://ehtv.fa.em2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs'},
        # ----- Added Dec 2026 from the USCIS H-1B employer list -----
        {'company': 'Emerson',
         'url': 'https://hdjq.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs'},
        {'company': 'Honeywell',
         'url': 'https://ibqbjb.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs'},
        {'company': 'Texas Instruments',
         'url': 'https://edbz.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX/jobs'},
        {'company': 'onsemi',
         'url': 'https://hctz.fa.us2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1001/jobs'},
        {'company': 'First Solar',
         'url': 'https://fa-esbv-saasfaprod1.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/jobs'},
    ]
    for cfg in oracle_configs:
        scrapers.append(OracleHCMScraper(
            company_name=cfg['company'], base_url=cfg['url']
        ))

    # ===== iCIMS =====
    icims_configs = [
        {'company': 'SSOE Group', 'url': 'https://careers-ssoe.icims.com/jobs/search?ss=1'},
        {'company': 'Marvin', 'url': 'https://careers-marvin.icims.com/jobs/search'},
        {'company': 'EMCOR Group', 'url': 'https://careers-emcorgroup.icims.com/jobs/search?ss=1'},
    ]
    for cfg in icims_configs:
        scrapers.append(ICIMSScraper(
            company_name=cfg['company'], base_url=cfg['url']
        ))

    # ===== ASHBY =====
    ashby_configs = [
        {'company': 'Mariana Minerals', 'slug': 'marianaminerals'},
        {'company': 'Matic Robots', 'slug': 'Maticrobots'},
        {'company': 'Fellow Products', 'slug': 'fellowproducts'},
        # ----- Added Dec 2026 from the USCIS H-1B employer list -----
        {'company': 'Crusoe', 'slug': 'crusoe'},
        {'company': 'Etched', 'slug': 'etched'},
        {'company': 'Skydio', 'slug': 'skydio'},
        {'company': '1X Technologies', 'slug': '1x'},
        {'company': 'Form Energy', 'slug': 'formenergy'},
        {'company': 'Lambda', 'slug': 'lambda'},
        {'company': 'Sunday Robotics', 'slug': 'sunday'},
    ]
    for cfg in ashby_configs:
        scrapers.append(AshbyScraper(
            company_name=cfg['company'],
            base_url=f"https://jobs.ashbyhq.com/{cfg['slug']}",
            board_slug=cfg['slug'],
        ))

    # ===== TALEO =====
    scrapers.append(TaleoScraper(
        company_name='Dyno Nobel',
        base_url='https://phh.tbe.taleo.net/phh02/ats/careers/v2/searchResults?org=DYNONOBEL&cws=43',
    ))

    # ===== SAP SUCCESSFACTORS =====
    # These sites all use SF backend; dedicated scraper
    # handles sort by date + pagination properly.
    successfactors_configs = [
        {'company': 'AMETEK',
         'url': 'https://jobs.ametek.com/search/'},
        {'company': 'BD',
         'url': 'https://jobs.bd.com/en/search-jobs/'},
        {'company': 'Tenneco',
         'url': 'https://jobs.tenneco.com/search/'},
        {'company': 'ASSA ABLOY',
         'url': 'https://assaabloy.jobs2web.com/search/'},
        {'company': 'Schaeffler',
         'url': 'https://jobs.schaeffler.com/search/'},
        {'company': 'ATS Automation',
         'url': 'https://jobs.atsautomation.com/search/'},
        {'company': 'Sloan Valve',
         'url': 'https://jobs.sloan.com/search/'},
        {'company': 'Dana Inc',
         'url': 'https://jobs.dana.com/search/'},
        {'company': 'Landis+Gyr',
         'url': 'https://careers.landisgyr.com/search/?optionsFacetsDD_country=US'},
        {'company': 'ZF Group',
         'url': 'https://jobs.zf.com/search/?optionsFacetsDD_country=US'},
        {'company': 'Hyundai',
         'url': 'https://careers-americas.hyundai.com/hatci/search/'},
        {'company': 'Lincoln Electric',
         'url': 'https://jobs.lincolnelectric.com/search/'},
        # ----- Added Dec 2026 from the USCIS H-1B employer list -----
        {'company': 'Boston Scientific',
         'url': 'https://jobs.bostonscientific.com/search/'},
        {'company': 'Corning',
         'url': 'https://corningjobs.corning.com/search/'},
        {'company': 'Celestica',
         'url': 'https://careers.celestica.com/search/'},
        {'company': 'Kiewit',
         'url': 'https://kiewitcareers.kiewit.com/search/',
         'us_code_only': True},
        {'company': 'PACCAR',
         'url': 'https://jobs.paccar.com/search/',
         'us_code_only': True},
        {'company': 'Black & Veatch',
         'url': 'https://careers.bv.com/search/',
         'us_code_only': True},
        {'company': 'Lear',
         'url': 'https://jobs.lear.com/search/',
         'us_code_only': True},
        {'company': 'Teradyne',
         'url': 'https://jobs.teradyne.com/search/',
         'us_code_only': True},
    ]
    for cfg in successfactors_configs:
        scrapers.append(SuccessFactorsScraper(
            company_name=cfg['company'],
            base_url=cfg['url'],
            us_code_only=cfg.get('us_code_only', False),
        ))

    # ===== PLAYWRIGHT (for JS-rendered sites) =====
    playwright_configs = [
        {'company': 'Apple',
         'url': 'https://jobs.apple.com/en-us/search?location=united-states-USA&team=mechanical-engineering-HRDWR-ME&sort=newest',
         'wait': 'a[href*="/details/"]',
         'pattern': r'/details/\d+', 'strict': True},
        {'company': 'ASML',
         'url': 'https://www.asml.com/en/careers/find-your-job?job_country=US&job_type=Fix',
         'pattern': r'/find-your-job/[^/?]+-j\d+', 'strict': True,
         'next': 'button[aria-label="Next page"]:not([disabled])'},
        {'company': 'Veeco',
         'url': 'https://careers.veeco.com/'},
        {'company': 'HARMAN',
         'url': 'https://jobsearch.harman.com/en_US/careers/SearchJobs/?2039=%5B60006%5D&2039_format=2669&listFilterMode=1&jobRecordsPerPage=20&jobSort=postedDate&jobSortDirection=DESC&jobOffset=0',
         'pattern': r'/JobDetail/', 'strict': True},
        {'company': 'Siemens Energy',
         'url': 'https://jobs.siemens-energy.com/en_US/jobs/Jobs/'},
        {'company': 'The Boring Company',
         'url': 'https://www.boringcompany.com/careers'},
        {'company': 'Volvo Group',
         'url': 'https://jobs.volvogroup.com/?locale=en-EN'},
        {'company': 'ams-OSRAM',
         'url': 'https://jobs.ams-osram.com/en?locations.country=United%20States'},
        {'company': 'ChargePoint',
         'url': 'https://www.chargepoint.com/en-gb/about/opportunities'},
        {'company': 'Agility Robotics',
         'url': 'https://www.agilityrobotics.com/careers'},
        {'company': 'Formlabs',
         'url': 'https://careers.formlabs.com/'},
        {'company': 'Skyryse',
         'url': 'https://www.skyryse.com/jobs'},
        {'company': 'Lunar Energy',
         'url': 'https://www.lunarenergy.com/careers'},
        {'company': 'Brunswick',
         'url': 'https://www.brunswick.com/careers/search-jobs'},
        {'company': 'Addium',
         'url': 'https://addium.bamboohr.com/careers'},
        {'company': 'Vantedge Medical',
         'url': 'https://recruiting.paylocity.com/recruiting/jobs/All/73eb21ac-b2c3-4172-930c-67b6252d5b8b/Vantedge-Medical-Group'},
        {'company': 'Halo Industries',
         'url': 'https://apply.workable.com/halo-industries/'},
        {'company': 'Amperesand.io',
         'url': 'https://amperesand.io/careers'},
        {'company': 'Legence',
         'url': 'https://jobs.dayforcehcm.com/legence/studentportal'},
        {'company': 'Clark Nexsen',
         'url': 'https://jobs.silkroad.com/JMT/ClarkNexsenCareers'},
        {'company': 'Manitou Group',
         'url': 'https://careers.manitou-group.com/offers/?type_contrat=3686'},
        {'company': 'ASM International',
         'url': 'https://www.asm.com/open-vacancies?Location=us--arizona--chandler'},
        {'company': 'Lonza',
         'url': 'https://lonza.talent-community.com/app/project?userLocation=US%253A0'},
        {'company': 'Rep Fitness',
         'url': 'https://repfitness.com/pages/rep-careers'},
        {'company': 'Standard Subsea',
         'url': 'https://www.standardsubsea.com/careers'},
        # ----- Added Oct 2026 from "New Career Links" bookmarks -----
        {'company': 'Shinkei',
         'url': 'https://careers.kula.ai/shinkei',
         'pattern': r'/shinkei/\d+-'},
        {'company': 'Jordan & Skala Engineers',
         'url': 'https://www.jordanskala.com/careers/current-openings/'},
        {'company': 'JTEKT North America',
         'url': 'https://jobs.dayforcehcm.com/JTEKT/CANDIDATEPORTAL'},
        {'company': 'EwingCole',
         'url': 'https://recruiting.paylocity.com/recruiting/jobs/All/51ea68bb-1bab-467d-89a7-f55fce6e8647/EwingCole-Inc'},
        {'company': 'Linewise',
         'url': 'https://linewise.io/careers/'},
        {'company': 'Bosch',
         'url': 'https://jobs.bosch.com/en/?country=us&pages=10'},
        {'company': 'Quantum Computing Inc',
         'url': 'https://quantum-computing-inc.alphastaff-hiring.com/'},
        {'company': 'Panasonic',
         'url': 'https://careers.na.panasonic.com/jobs?page=1&location=United%20States&woe=12&regionCode=US&stretchUnit=MILES&stretch=50&sortBy=posted_date&limit=100&categories=Engineering%7CManufacturing%7CProduction&keywords=mechanical&descending=true'},
        # ----- Added Dec 2026 from bookmarks -----
        {'company': 'Bristol Bay',
         'url': 'https://jobs.dayforcehcm.com/bbch/BBCHCANDIDATEPORTAL',
         'pattern': r'/BBCHCANDIDATEPORTAL/jobs/\d+', 'strict': True},
        {'company': 'Amazon',
         'url': 'https://atoz.amazon/en-us/jobs/search?q=mechanical&sort=RECENT&filters=%5B%7B%22filterName%22%3A%22country%22%2C%22filterValues%22%3A%5B%22USA%22%5D%7D%5D',
         'pattern': r'/jobs/job/\d+', 'strict': True},
        {'company': 'Omterra',
         'url': 'https://jobs.omterra.com/en_US/jobs/Jobs/?29454=1899100&29454_format=11381&29457=102156&29457_format=11384&listFilterMode=1&folderRecordsPerPage=20&folderOffset=0',
         'pattern': r'/FolderDetail/', 'strict': True},
        # ----- Added Dec 2026 from the USCIS H-1B employer list -----
        {'company': 'Siemens',
         'url': 'https://jobs.siemens.com/en_US/externaljobs/SearchJobs/mechanical%20engineer?folderSort=postedDate&folderSortDirection=DESC&folderRecordsPerPage=20&folderOffset=0',
         'pattern': r'/JobDetail/', 'strict': True},
        {'company': 'Jacobs',
         'url': 'https://careers.jacobs.com/en_US/careers/SearchJobs/mechanical%20engineer?jobRecordsPerPage=20&jobSort=postedDate&jobSortDirection=DESC&jobOffset=0',
         'pattern': r'/JobDetail/', 'strict': True},
        {'company': 'Milwaukee Tool',
         'url': 'https://www.milwaukeetool.jobs/JobSearch',
         'pattern': r'/Jobdetails\?', 'strict': True,
         'next': 'a.job-listing__results-load-more'},
        {'company': 'Symbotic',
         'url': 'https://www.symbotic.com/careers/jobs/',
         'pattern': r'/careers/jobs/R\d+', 'strict': True},
    ]
    for cfg in playwright_configs:
        scrapers.append(PlaywrightScraper(
            company_name=cfg['company'],
            base_url=cfg['url'],
            wait_selector=cfg.get('wait'),
            job_link_pattern=cfg.get('pattern'),
            pattern_only=cfg.get('strict', False),
            next_button=cfg.get('next'),
        ))

    # ===== ADP (myjobs sites and Workforce Now widgets) =====
    adp_configs = [
        {'company': 'Hendrickson',
         'url': 'https://myjobs.adp.com/hendrickson/cx/job-listing'},
        {'company': 'Audubon',
         'url': 'https://myjobs.adp.com/auduboncorporatecareers/cx/job-listing'},
        {'company': 'Pelican Energy Consultants',
         'url': 'https://www.pelicanenergy.com/careers-employment'},
        {'company': 'UG2',
         'url': 'https://myjobs.adp.com/ug2/cx/job-listing'},
        {'company': 'Advics',
         'url': 'https://myjobs.adp.com/advicscareers/cx/job-listing'},
        {'company': 'Modineer',
         'url': 'https://workforcenow.adp.com/mascsr/default/mdf/recruitment/recruitment.html?cid=582157cb-34cb-4bca-8237-ec7c1f3fd8d1&ccId=19000101_000001&lang=en_US'},
    ]
    for cfg in adp_configs:
        scrapers.append(ADPScraper(
            company_name=cfg['company'], base_url=cfg['url']
        ))

    # ===== OTHER PLATFORMS (see feed_scrapers.py) =====
    scrapers.append(PhenomScraper(
        'Cisco', 'https://careers.cisco.com/global/en/search-results'))
    scrapers.append(PhenomScraper(
        'ITW', 'https://careers.itw.com/us/en/search-results'))
    scrapers.append(EightfoldScraper(
        'Applied Materials', 'https://careers.appliedmaterials.com/careers',
        domain='appliedmaterials.com'))
    scrapers.append(EightfoldScraper(
        'Fortive', 'https://fortive.eightfold.ai/careers',
        domain='fortive.com'))
    scrapers.append(DirectEmployersScraper(
        'AECOM', 'https://aecom.jobs/'))
    scrapers.append(DirectEmployersScraper(
        'Cummins', 'https://cummins.jobs/'))
    scrapers.append(SuccessFactorsApiScraper(
        'Modine', 'https://careers.modine.com/'))
    scrapers.append(SuccessFactorsApiScraper(
        'Atlas Copco', 'https://www.jobs.atlascopcogroup.com/',
        us_filter={'mfield3': ['United States']}))
    scrapers.append(SuccessFactorsApiScraper(
        'Danfoss', 'https://jobs.danfoss.com/', locale='en_GB',
        us_filter={'jobLocationCountry': ['United States']}))
    scrapers.append(KnorrBremseScraper(
        'Bendix (Knorr-Bremse)',
        'https://careers.knorr-bremse.com/Bendix/content/search/?locale=en_US'))
    scrapers.append(UKGReadyScraper(
        'Karma Automotive',
        'https://secure3.entertimeonline.com/ta/6119018.careers'))
    scrapers.append(PaycorScraper(
        'Davies Engineering Group',
        'https://recruitingbypaycor.com/career/CareerHome.action?clientId=8a7883d09f8b93be019fa434e4390702'))
    scrapers.append(PaycorScraper(
        'Bandit Industries',
        'https://recruitingbypaycor.com/career/CareerHome.action?clientId=8a7883d06ad77017016ae5d5c083191d'))
    scrapers.append(HeadingListScraper(
        'PFC Brakes', 'https://pfcbrakes.com/careers/'))

    # ----- Added Dec 2026 from the USCIS H-1B employer list -----
    scrapers.append(LeverScraper(
        'Zoox', 'https://jobs.lever.co/zoox'))
    scrapers.append(LeverScraper(
        'Mainspring Energy', 'https://jobs.lever.co/mainspringenergy'))
    scrapers.append(LeverScraper(
        'Dexterity', 'https://jobs.lever.co/dexterity'))
    scrapers.append(LeverScraper(
        'Commonwealth Fusion Systems', 'https://jobs.lever.co/cfsenergy'))
    scrapers.append(EightfoldScraper(
        'Qualcomm', 'https://careers.qualcomm.com/careers',
        domain='qualcomm.com'))
    scrapers.append(EightfoldScraper(
        'Lam Research', 'https://careers.lamresearch.com/careers',
        domain='lamresearch.com'))
    scrapers.append(EightfoldScraper(
        'John Deere', 'https://careers.deere.com/careers',
        domain='johndeere.com'))
    scrapers.append(EightfoldScraper(
        'Eaton', 'https://eaton.eightfold.ai/careers',
        domain='eaton.com'))
    scrapers.append(PhenomScraper(
        'Trane Technologies',
        'https://careers.tranetechnologies.com/global/en/search-results'))
    scrapers.append(SuccessFactorsApiScraper(
        'TE Connectivity', 'https://careers.te.com/'))
    scrapers.append(SuccessFactorsApiScraper(
        'Skyworks', 'https://careers.skyworksinc.com/'))
    scrapers.append(SuccessFactorsApiScraper(
        'CNH Industrial', 'https://join.cnh.com/'))
    scrapers.append(EightfoldScraper(
        'Infineon', 'https://jobs.infineon.com/careers',
        domain='infineon.com'))
    scrapers.append(DirectEmployersScraper(
        'Burns & McDonnell', 'https://burnsmcd.jobs/'))
    scrapers.append(SmartRecruitersScraper(
        'Western Digital',
        'https://careers.smartrecruiters.com/WesternDigital'))
    scrapers.append(StellantisScraper(
        'Stellantis', 'https://careers.stellantis.com/job-search-results/'))
    scrapers.append(KochScraper(
        'Molex',
        'https://koch.avature.net/en_US/careers/SearchJobs/?732=6322'
        '&listFilterMode=1&jobRecordsPerPage=20'
        '&jobSort=postedDate&jobSortDirection=DESC'))

    # ----- Added Dec 30, 2026: big names missing from the H-1B list -----
    scrapers.append(GreenhouseScraper(
        'Anthropic', 'https://job-boards.greenhouse.io/anthropic',
        board_token='anthropic'))
    scrapers.append(WorkdayScraper(
        'Slate Auto', 'https://recar.wd108.myworkdayjobs.com/SLATEcareers',
        newest_first=True, all_us=True))
    scrapers.append(WorkdayScraper(
        'Equinix', 'https://equinix.wd1.myworkdayjobs.com/External',
        newest_first=True, us_facet=True))
    scrapers.append(WorkdayScraper(
        'NXP', 'https://nxp.myworkdayjobs.com/careers',
        newest_first=True, us_facet=True))
    scrapers.append(PhenomScraper(
        'Eli Lilly', 'https://careers.lilly.com/us/en/search-results'))
    scrapers.append(PhenomScraper(
        'Honda', 'https://careers.honda.com/us/en/search-results',
        country_name='United States'))
    scrapers.append(EightfoldScraper(
        'Whirlpool', 'https://jobs.whirlpool.com/careers',
        domain='whirlpool.com'))
    scrapers.append(LenovoScraper(
        'Lenovo', 'https://jobs.lenovo.com/en_US/careers/SearchJobs/engineer/'))
    scrapers.append(GoogleScraper(
        'Google',
        'https://www.google.com/about/careers/applications/jobs/results/'))
    scrapers.append(MetaScraper(
        'Meta', 'https://www.metacareers.com/jobsearch/'))
    scrapers.append(SLBScraper(
        'SLB', 'https://careers.slb.com/job-listing'))

    # ===== USCIS H-1B EMPLOYER FILE (see h1b_employers.py) =====
    employers = []
    for class_name, table in H1B_TABLES.items():
        scraper_class = globals().get(class_name) or getattr(
            board_scrapers, class_name)
        for company, url, *extra in table:
            employers.append(scraper_class(
                company, url, **(extra[0] if extra else {})))
    # Mix the job boards, so that no single one gets all its requests at once
    random.Random(1).shuffle(employers)
    scrapers.extend(employers)

    return scrapers
