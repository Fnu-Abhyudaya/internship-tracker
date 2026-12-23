"""Configuration for all company career page scrapers."""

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
    PhenomScraper, UKGReadyScraper, PaycorScraper, HeadingListScraper
)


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
        {'company': 'Fellow Products', 'token': 'fellowproducts'},
        {'company': 'Salient Motion', 'token': 'salientmotion'},
        {'company': 'Amperesand', 'token': 'amperesand'},
        {'company': 'Figure', 'token': 'figureai'},
        {'company': 'DMC Engineering', 'token': 'dmcengineering'},
        {'company': 'Vast', 'token': 'vast'},
        {'company': 'Zipline', 'token': 'flyzipline'},
        # BlackSea Technologies' jobs are now posted by AEVEX
        {'company': 'BlackSea Technologies (AEVEX)',
         'token': 'aevexaerospace'},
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
         'url': 'https://jobs.nokia.com/en/sites/CX_1/jobs'},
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
        {'company': 'Danfoss',
         'url': 'https://jobs.danfoss.com/search/'},
        {'company': 'ASSA ABLOY',
         'url': 'https://assaabloy.jobs2web.com/search/'},
        {'company': 'Schaeffler',
         'url': 'https://jobs.schaeffler.com/search/'},
        {'company': 'ATS Automation',
         'url': 'https://jobs.atsautomation.com/search/'},
        {'company': 'Fresenius Medical Care',
         'url': 'https://jobs.freseniusmedicalcare.com/search/'},
        {'company': 'Sloan Valve',
         'url': 'https://jobs.sloan.com/search/'},
        {'company': 'Dana Inc',
         'url': 'https://jobs.dana.com/search/'},
        {'company': 'AECOM',
         'url': 'https://aecom.jobs/search/'},
        {'company': 'Landis+Gyr',
         'url': 'https://careers.landisgyr.com/search/?optionsFacetsDD_country=US&optionsFacetsDD_customfield2=Intern'},
        {'company': 'Lincoln Electric',
         'url': 'https://jobs.lincolnelectric.com/search/'},
    ]
    for cfg in successfactors_configs:
        scrapers.append(SuccessFactorsScraper(
            company_name=cfg['company'],
            base_url=cfg['url'],
        ))

    # ===== PLAYWRIGHT (for JS-rendered sites) =====
    playwright_configs = [
        {'company': 'Bendix (Knorr-Bremse)',
         'url': 'https://careers.knorr-bremse.com/Bendix/content/search/?locale=en_US&keyword=intern',
         'wait': '.jobTitle, .jobs-list, [class*="job"]'},
        {'company': 'Tesla',
         'url': 'https://www.tesla.com/careers/search/?region=5&site=US&query=intern',
         'wait': '[class*="result"]'},
        {'company': 'Apple',
         'url': 'https://jobs.apple.com/en-us/search?location=united-states-USA&team=internships-STDNT-INTRN',
         'wait': 'a[href*="/details/"]'},
        {'company': 'AMD',
         'url': 'https://careers.amd.com/careers-home/jobs?categories=Student%20%2F%20Intern%20%2F%20Temp&limit=100'},
        {'company': 'ASML',
         'url': 'https://www.asml.com/en/careers/find-your-job?job_country=US&job_type=Internship'},
        {'company': 'Altec',
         'url': 'https://jobs.altec.com/search/intern/jobs/within/50/miles?location_country=United+States'},
        {'company': 'Cummins',
         'url': 'https://cummins.jobs/jobs/?location=united+states&q=intern'},
        {'company': 'Veeco',
         'url': 'https://careers.veeco.com/'},
        {'company': 'HARMAN',
         'url': 'https://jobsearch.harman.com/en_US/careers/SearchJobs/intern?2039=%5B60006%5D&2039_format=2669'},
        {'company': 'Hyundai',
         'url': 'https://careers-americas.hyundai.com/hatci/search/?q=intern'},
        {'company': 'Siemens Energy',
         'url': 'https://jobs.siemens-energy.com/en_US/jobs/Jobs/'},
        {'company': 'Atlas Copco',
         'url': 'https://www.atlascopco.com/en-in/jobs/job-overview?country=United%20States&keyword=intern'},
        {'company': 'Applied Materials',
         'url': 'https://careers.appliedmaterials.com/careers?query=intern&location=United+States'},
        {'company': 'The Boring Company',
         'url': 'https://www.boringcompany.com/careers'},
        {'company': 'Volvo Group',
         'url': 'https://jobs.volvogroup.com/?locale=en-EN'},
        {'company': 'ams-OSRAM',
         'url': 'https://jobs.ams-osram.com/en?locations.country=United%20States'},
        {'company': 'ZF Group',
         'url': 'https://jobs.zf.com/search/?optionsFacetsDD_shifttype=Internship+%2F+Co-Op&optionsFacetsDD_country=US'},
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
        {'company': 'Fortive',
         'url': 'https://fortive.eightfold.ai/careers?query=intern&location=United+States'},
        {'company': 'Brunswick',
         'url': 'https://www.brunswick.com/careers/search-jobs'},
        {'company': 'ITW',
         'url': 'https://careers.itw.com/us/en/search-results?category=Internships'},
        {'company': 'WSP',
         'url': 'https://www.wsp.com/en-us/careers/job-opportunities?country=US'},
        {'company': 'Addium',
         'url': 'https://addium.bamboohr.com/careers'},
        {'company': 'Vantedge Medical',
         'url': 'https://recruiting.paylocity.com/recruiting/jobs/All/73eb21ac-b2c3-4172-930c-67b6252d5b8b/Vantedge-Medical-Group'},
        {'company': 'Halo Industries',
         'url': 'https://apply.workable.com/halo-industries/'},
        {'company': 'ProMach',
         'url': 'https://recruiting.ultipro.com/PRO1027PROMA/JobBoard/4f2e6cdb-74ae-4dd0-a40e-ad85f30f189c/?q=intern'},
        {'company': 'CIRTEC Medical',
         'url': 'https://cirteccareers.ttcportals.com/search/jobs?q=intern'},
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
        {'company': 'Modine',
         'url': 'https://careers.modine.com/go/InternCo-op/9564400/'},
        {'company': 'Jordan & Skala Engineers',
         'url': 'https://www.jordanskala.com/careers/current-openings/'},
        {'company': 'JTEKT North America',
         'url': 'https://jobs.dayforcehcm.com/JTEKT/CANDIDATEPORTAL'},
        {'company': 'AprilAire',
         'url': 'https://careers.aprilaire.com/jobs?page=1&sortBy=posted_date&descending=true'},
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
    ]
    for cfg in playwright_configs:
        scrapers.append(PlaywrightScraper(
            company_name=cfg['company'],
            base_url=cfg['url'],
            wait_selector=cfg.get('wait'),
            job_link_pattern=cfg.get('pattern'),
            pattern_only=cfg.get('strict', False),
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

    return scrapers
