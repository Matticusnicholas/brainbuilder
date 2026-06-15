"""Append a curated batch of additional natural compounds to compounds.json.

SMILES are fetched LIVE from PubChem by CID (never hand-typed) and validated with
RDKit before being written. Re-runnable: skips ids that already exist.
    python scripts/add_compounds.py
"""
import json
import os
import time
import urllib.request

from rdkit import Chem
from rdkit import RDLogger

RDLogger.DisableLog("rdApp.*")

HERE = os.path.dirname(__file__)
PATH = os.path.join(HERE, "..", "data", "compounds.json")

# New compounds (no SMILES here — fetched from PubChem by CID). cid=None => mixture/non-dockable.
NEW = [
    {"id": "galantamine", "name": "Galantamine", "category": "herb", "bioactive": "galantamine", "cid": 9651,
     "mechanism": "Reversible acetylcholinesterase inhibitor AND allosteric potentiator of nicotinic ACh receptors — a dual cholinergic action.",
     "targets": ["ACHE"], "benefit": "Approved for Alzheimer's; boosts acetylcholine for memory. Strong, real cholinergic effect.",
     "dose": {"min": 8, "max": 24, "typical": 16, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["PRESCRIPTION DRUG (Razadyne) — strong effect", "nausea/GI, bradycardia", "DO NOT stack with other cholinergics/AChE inhibitors"]},
     "mechanism_tags": ["cholinergic"], "evidence_grade": "A", "dockable": True,
     "citations": ["Loy & Schneider, Cochrane 2006 PMID 16437532"],
     "summary": "A plant alkaloid and approved Alzheimer's drug that raises acetylcholine; originally isolated from snowdrop and daffodil bulbs.",
     "sources": "Snowdrops (Galanthus), daffodils (Narcissus), and red spider lily."},

    {"id": "theobromine", "name": "Theobromine", "category": "amino-cholinergic", "bioactive": "theobromine", "cid": 5429,
     "mechanism": "Adenosine receptor antagonist (like caffeine but milder) plus mild PDE inhibition; gentle, longer-lasting stimulation with less jitter.",
     "targets": ["ADORA2A"], "benefit": "Mild alertness and mood lift; smoother and longer than caffeine.",
     "dose": {"min": 100, "max": 500, "typical": 250, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["generally well tolerated", "toxic to dogs/cats", "mild cardiovascular stimulation at high doses"]},
     "mechanism_tags": ["stimulant"], "evidence_grade": "B", "dockable": True,
     "citations": ["Baggott, Psychopharmacology 2013 (theobromine mood/cognition)"],
     "summary": "The gentle stimulant in chocolate — milder, smoother and longer-lasting than caffeine.",
     "sources": "Cacao (dark chocolate), tea, and the kola nut."},

    {"id": "eucalyptol", "name": "Sage / Eucalyptol (1,8-cineole)", "category": "herb", "bioactive": "1,8-cineole (eucalyptol)", "cid": 2758,
     "mechanism": "Inhibits acetylcholinesterase and butyrylcholinesterase; the aromatic compound behind sage's memory effects.",
     "targets": ["ACHE"], "benefit": "Improves memory and alertness; blood levels of 1,8-cineole correlate with cognitive performance.",
     "dose": {"min": 50, "max": 500, "typical": 300, "unit": "mg (sage extract)"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["prefer thujone-free sage (Salvia lavandulaefolia)", "essential oils are potent — don't overdo"]},
     "mechanism_tags": ["cholinergic"], "evidence_grade": "B", "dockable": True,
     "citations": ["Kennedy, J Psychopharmacol 2011 PMID 20937617"],
     "summary": "The fresh aromatic compound in sage, rosemary and eucalyptus — sage extracts measurably support memory and alertness.",
     "sources": "Sage, rosemary, eucalyptus, bay leaves, tea tree."},

    {"id": "lemon-balm", "name": "Lemon Balm (rosmarinic acid)", "category": "herb", "bioactive": "rosmarinic acid", "cid": 5281792,
     "mechanism": "Inhibits GABA transaminase (raising calming GABA) and acetylcholinesterase; binds nicotinic/muscarinic receptors.",
     "targets": ["ACHE"], "benefit": "Calming and anxiolytic, with improved mood and some memory effects.",
     "dose": {"min": 300, "max": 600, "typical": 600, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["additive sedation", "may affect thyroid (TSH) at high doses"]},
     "mechanism_tags": ["sedative-mild", "cholinergic"], "evidence_grade": "B", "dockable": True,
     "citations": ["Kennedy, Psychosom Med 2004 PMID 15272110"],
     "summary": "A gentle lemon-scented mint-family herb used for centuries to ease anxiety and lift mood.",
     "sources": "Lemon balm (Melissa officinalis); rosmarinic acid is also in rosemary, sage and basil."},

    {"id": "hesperetin", "name": "Hesperetin (citrus flavanone)", "category": "polyphenol", "bioactive": "hesperetin", "cid": 72281,
     "mechanism": "Improves cerebral blood flow, antioxidant and anti-inflammatory; the brain-active aglycone of orange-juice hesperidin.",
     "targets": [], "benefit": "Better blood flow and cognition shown with flavanone-rich orange juice.",
     "dose": {"min": 200, "max": 500, "typical": 300, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["excellent safety (food-derived)", "mild CYP3A interaction at high intake"]},
     "mechanism_tags": ["antioxidant"], "evidence_grade": "B", "dockable": True,
     "citations": ["Kean, Am J Clin Nutr 2015 PMID 25733639"],
     "summary": "The flavonoid that gives oranges much of their benefit — it crosses into the brain and supports blood flow.",
     "sources": "Oranges and citrus fruit (especially the juice and peel)."},

    {"id": "naringenin", "name": "Naringenin (grapefruit flavonoid)", "category": "polyphenol", "bioactive": "naringenin", "cid": 932,
     "mechanism": "Antioxidant and neuroprotective; modulates inflammation and supports BDNF in models.",
     "targets": [], "benefit": "Neuroprotection in animal models; human cognitive data limited.",
     "dose": {"min": 150, "max": 600, "typical": 300, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["inhibits CYP3A4 (the 'grapefruit effect') — drug interactions"]},
     "mechanism_tags": ["cyp-inhibitor", "antioxidant"], "evidence_grade": "C", "dockable": True,
     "citations": ["PMC examine naringenin"],
     "summary": "The bittersweet flavonoid in grapefruit — a neuroprotective antioxidant (and the cause of the 'grapefruit' drug interaction).",
     "sources": "Grapefruit, oranges, tomatoes."},

    {"id": "luteolin", "name": "Luteolin", "category": "polyphenol", "bioactive": "luteolin", "cid": 5280445,
     "mechanism": "Inhibits microglial activation and PDE; anti-neuroinflammatory ('brain fog'), MAO inhibition.",
     "targets": ["MAOA"], "benefit": "Anti-inflammatory, may ease 'brain fog'; mostly animal cognition data.",
     "dose": {"min": 100, "max": 300, "typical": 100, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["food-derived, low toxicity", "flavone CYP interaction plausible"]},
     "mechanism_tags": ["maoi-weak", "antioxidant"], "evidence_grade": "C", "dockable": True,
     "citations": ["Jang, J Neuroinflammation 2008 PMID 18799004"],
     "summary": "An anti-inflammatory plant flavonoid studied for calming brain inflammation and 'brain fog'.",
     "sources": "Celery, parsley, chamomile, peppers, broccoli, carrots."},

    {"id": "baicalein", "name": "Baicalein (Chinese skullcap)", "category": "polyphenol", "bioactive": "baicalein", "cid": 5281605,
     "mechanism": "MAO inhibition, GABA-A modulation, antioxidant, anti-amyloid; neuroprotective flavone.",
     "targets": ["MAOA", "MAOB"], "benefit": "Anxiolytic and neuroprotective in models; human cognition data limited.",
     "dose": {"min": 100, "max": 500, "typical": 200, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["theoretical MAOI/serotonergic interaction", "may affect blood thinners"]},
     "mechanism_tags": ["maoi-weak"], "evidence_grade": "C", "dockable": True,
     "citations": ["Sowndhararajan, Biomolecules 2017 PMID 29065450"],
     "summary": "A calming flavone from Chinese skullcap, long used in traditional medicine for anxiety and neuroprotection.",
     "sources": "Chinese skullcap root (Scutellaria baicalensis)."},

    {"id": "ferulic-acid", "name": "Ferulic Acid", "category": "polyphenol", "bioactive": "ferulic acid", "cid": 445858,
     "mechanism": "Small, brain-penetrant antioxidant that scavenges free radicals and supports the Nrf2 defense system.",
     "targets": ["KEAP1"], "benefit": "Antioxidant neuroprotection; studied in combination formulas for cognition.",
     "dose": {"min": 100, "max": 1000, "typical": 250, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["very safe (food-derived)"]},
     "mechanism_tags": ["antioxidant"], "evidence_grade": "C", "dockable": True,
     "citations": ["Mancuso, Free Radic Biol Med 2014 PMID 24632526"],
     "summary": "A small antioxidant from grains and coffee that readily crosses into the brain.",
     "sources": "Rice bran, oats, whole grains, coffee, apples."},

    {"id": "chlorogenic-acid", "name": "Chlorogenic Acid (coffee)", "category": "polyphenol", "bioactive": "chlorogenic acid", "cid": 1794427,
     "mechanism": "Antioxidant and anti-inflammatory; improves mood and alertness independent of caffeine.",
     "targets": [], "benefit": "Improved mood and alertness in trials of coffee polyphenols.",
     "dose": {"min": 200, "max": 600, "typical": 400, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["very safe (food-derived)"]},
     "mechanism_tags": ["antioxidant"], "evidence_grade": "C", "dockable": True,
     "citations": ["Saitou, Nutrients 2018 PMID 30274327"],
     "summary": "The main antioxidant in coffee beyond caffeine — linked to better mood and alertness on its own.",
     "sources": "Coffee beans (especially green/unroasted), apples, pears."},

    {"id": "piperine", "name": "Piperine (black pepper)", "category": "polyphenol", "bioactive": "piperine", "cid": 638024,
     "mechanism": "MAO inhibition and a potent absorption enhancer — blocks CYP3A4/P-gp, dramatically raising bioavailability of other compounds (e.g. curcumin).",
     "targets": ["MAOA", "MAOB"], "benefit": "Boosts absorption of co-taken nutrients; mild mood/cognition effects.",
     "dose": {"min": 5, "max": 20, "typical": 10, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["POTENT CYP3A4/P-gp inhibitor — raises blood levels of many medications", "use cautiously with any drug"]},
     "mechanism_tags": ["cyp-inhibitor", "maoi-weak"], "evidence_grade": "C", "dockable": True,
     "citations": ["Shoba, Planta Med 1998 PMID 9619120"],
     "summary": "The pungent compound in black pepper that sharply boosts the absorption of other supplements — powerful, but it also raises drug levels.",
     "sources": "Black pepper and long pepper."},

    {"id": "forskolin", "name": "Forskolin (Coleus)", "category": "herb", "bioactive": "forskolin", "cid": 47936,
     "mechanism": "Directly activates adenylyl cyclase, raising cellular cAMP — a second messenger tied to memory (CREB) signaling.",
     "targets": [], "benefit": "Raises cAMP; explored for memory and mood, often paired with artichoke (a PDE inhibitor).",
     "dose": {"min": 25, "max": 100, "typical": 50, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["lowers blood pressure", "avoid with blood thinners and BP meds"]},
     "mechanism_tags": ["anticoagulant-mild"], "evidence_grade": "C", "dockable": True,
     "citations": ["Examine forskolin monograph"],
     "summary": "A compound from an Indian coleus root that raises cellular cAMP, a key memory-signaling molecule.",
     "sources": "Indian coleus root (Coleus forskohlii / Plectranthus barbatus)."},

    {"id": "tanshinone", "name": "Tanshinone IIA (danshen)", "category": "herb", "bioactive": "tanshinone IIA", "cid": 164676,
     "mechanism": "Acetylcholinesterase inhibition, anti-amyloid and anti-inflammatory; neuroprotective in stroke/AD models.",
     "targets": ["ACHE"], "benefit": "Neuroprotection in models; human cognition data limited.",
     "dose": {"min": 10, "max": 80, "typical": 40, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["may affect blood thinners (danshen-warfarin interaction)"]},
     "mechanism_tags": ["anticoagulant", "cholinergic"], "evidence_grade": "C", "dockable": True,
     "citations": ["Examine danshen; Subedi 2021 review"],
     "summary": "The red pigment from danshen (red sage) root, a staple of Chinese medicine for circulation and the brain.",
     "sources": "Red sage / danshen root (Salvia miltiorrhiza)."},

    {"id": "gingerol", "name": "6-Gingerol (ginger)", "category": "polyphenol", "bioactive": "6-gingerol", "cid": 442793,
     "mechanism": "Antioxidant and anti-inflammatory; supports cholinergic function and reduces neuroinflammation in models.",
     "targets": [], "benefit": "Antioxidant neuroprotection; some attention/memory signals from ginger extracts.",
     "dose": {"min": 250, "max": 1000, "typical": 500, "unit": "mg ginger extract"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["may mildly thin blood at high doses"]},
     "mechanism_tags": ["anticoagulant-mild", "antioxidant"], "evidence_grade": "C", "dockable": True,
     "citations": ["Saenghong, Evid Based Complement Alternat Med 2012 PMID 22191073"],
     "summary": "The active warming compound in fresh ginger, with antioxidant and anti-inflammatory effects on the brain.",
     "sources": "Fresh ginger root."},

    {"id": "carnosine", "name": "L-Carnosine", "category": "amino-cholinergic", "bioactive": "carnosine (beta-alanyl-L-histidine)", "cid": 439224,
     "mechanism": "Antioxidant dipeptide that buffers and protects brain proteins from oxidative and glycation damage.",
     "targets": [], "benefit": "Neuroprotective antioxidant; studied in autism and aging.",
     "dose": {"min": 500, "max": 2000, "typical": 1000, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["well tolerated"]},
     "mechanism_tags": ["antioxidant"], "evidence_grade": "C", "dockable": True,
     "citations": ["Chez, J Child Neurol 2002 PMID 12585724"],
     "summary": "A dipeptide concentrated in muscle and brain that shields proteins from oxidative and sugar damage.",
     "sources": "Red meat, poultry, fish; the body also makes it."},

    {"id": "agmatine", "name": "Agmatine", "category": "amino-cholinergic", "bioactive": "agmatine sulfate", "cid": 199,
     "mechanism": "Modulates NMDA receptors and imidazoline/alpha-2 receptors; involved in mood, neuroprotection and stress resilience.",
     "targets": ["GRIN2B"], "benefit": "Explored for mood and neuroprotection; modulates the glutamate system.",
     "dose": {"min": 250, "max": 1000, "typical": 500, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["generally well tolerated; GI at high doses"]},
     "mechanism_tags": ["nmda-modulator"], "evidence_grade": "C", "dockable": True,
     "citations": ["Neis, Prog Neuropsychopharmacol Biol Psychiatry 2017 PMID 27939420"],
     "summary": "A molecule made from the amino acid arginine that fine-tunes the brain's glutamate (NMDA) system and mood.",
     "sources": "Fermented foods (beer, wine, aged products); made in the body from arginine."},

    {"id": "boswellic-acid", "name": "Boswellic Acid (frankincense)", "category": "herb", "bioactive": "AKBA (acetyl-keto-boswellic acid)", "cid": 11168387,
     "mechanism": "Inhibits 5-lipoxygenase, lowering neuroinflammation; antioxidant and anti-amyloid in models.",
     "targets": [], "benefit": "Anti-neuroinflammatory; explored for cognition and brain injury.",
     "dose": {"min": 100, "max": 500, "typical": 300, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["generally well tolerated; mild GI"]},
     "mechanism_tags": [], "evidence_grade": "C", "dockable": True,
     "citations": ["Sayed, Nutr Neurosci 2018"],
     "summary": "An anti-inflammatory resin acid from frankincense, used for thousands of years and studied for brain inflammation.",
     "sources": "Frankincense resin (Boswellia serrata)."},

    {"id": "asiatic-acid", "name": "Gotu Kola (asiatic acid)", "category": "herb", "bioactive": "asiatic acid", "cid": 119034,
     "mechanism": "Supports BDNF, mitochondrial biogenesis and the Nrf2 antioxidant response; promotes dendrite growth.",
     "targets": ["KEAP1"], "benefit": "Memory, mood and neuroplasticity in traditional use and models.",
     "dose": {"min": 250, "max": 750, "typical": 500, "unit": "mg extract"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["rare hepatotoxicity at high/prolonged doses", "avoid in pregnancy"]},
     "mechanism_tags": ["hepatotoxic"], "evidence_grade": "C", "dockable": True,
     "citations": ["Wattanathorn, J Ethnopharmacol 2008 PMID 18191355"],
     "summary": "A triterpene from the gotu kola herb, used in Ayurveda and traditional medicine to support memory and calm.",
     "sources": "Gotu kola (Centella asiatica), a creeping marsh plant."},

    {"id": "lutein", "name": "Lutein", "category": "vitamin", "bioactive": "lutein (carotenoid)", "cid": 5281243,
     "mechanism": "A carotenoid that accumulates in the brain and eye, protecting neural membranes from oxidation and supporting processing speed.",
     "targets": [], "benefit": "Better processing speed and cognition in aging, especially with zeaxanthin.",
     "dose": {"min": 10, "max": 20, "typical": 12, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["very safe (food carotenoid)", "high doses may tint skin"]},
     "mechanism_tags": ["antioxidant"], "evidence_grade": "B", "dockable": False,
     "citations": ["Hammond, Front Aging Neurosci 2017 PMID 29259554"],
     "summary": "The yellow eye-and-brain carotenoid that builds up in neural tissue and supports cognition as we age.",
     "sources": "Kale, spinach, egg yolks, corn, leafy greens."},

    {"id": "astaxanthin", "name": "Astaxanthin", "category": "vitamin", "bioactive": "astaxanthin (carotenoid)", "cid": 5281224,
     "mechanism": "An exceptionally strong antioxidant carotenoid — one of the few that crosses the blood-brain barrier.",
     "targets": [], "benefit": "Antioxidant neuroprotection; some memory signals in older adults.",
     "dose": {"min": 4, "max": 12, "typical": 8, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["very safe", "high doses may tint skin reddish"]},
     "mechanism_tags": ["antioxidant"], "evidence_grade": "C", "dockable": False,
     "citations": ["Katagiri, J Clin Biochem Nutr 2012 PMID 22962526"],
     "summary": "The red antioxidant that makes salmon and shrimp pink — uniquely powerful and one of few carotenoids that reach the brain.",
     "sources": "Salmon, shrimp, krill, and the microalgae they eat (Haematococcus)."},

    {"id": "vitamin-k2", "name": "Vitamin K2 (MK-7)", "category": "vitamin", "bioactive": "menaquinone-7", "cid": 5282367,
     "mechanism": "Supports brain-cell membrane sphingolipids and healthy vascular calcium handling (works with vitamin D).",
     "targets": [], "benefit": "Vascular and membrane support; indirect cognitive/longevity interest.",
     "dose": {"min": 90, "max": 200, "typical": 100, "unit": "ug"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "ug/day", "flags": ["interferes with warfarin (vitamin K) — avoid if on it"]},
     "mechanism_tags": [], "evidence_grade": "C", "dockable": False,
     "citations": ["Examine vitamin K2 monograph"],
     "summary": "A fermented form of vitamin K that supports brain-cell membranes and directs calcium away from arteries.",
     "sources": "Natto (fermented soy), hard cheeses, egg yolks, goose liver."},

    {"id": "theacrine", "name": "Theacrine (kucha tea)", "category": "amino-cholinergic", "bioactive": "theacrine", "cid": 392005,
     "mechanism": "A caffeine-like adenosine/dopamine modulator that resists tolerance — energy and focus without the usual habituation.",
     "targets": ["ADORA2A"], "benefit": "Sustained energy, focus and mood; less tolerance buildup than caffeine.",
     "dose": {"min": 50, "max": 300, "typical": 150, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["mild stimulant — cardiovascular caution at high doses"]},
     "mechanism_tags": ["stimulant"], "evidence_grade": "C", "dockable": True,
     "citations": ["Kuhman, Nutrients 2015 (theacrine energy/focus)"],
     "summary": "A caffeine cousin from kucha tea that gives clean energy and focus without building tolerance as fast.",
     "sources": "Kucha tea (Camellia assamica var. kucha) and cupuaçu fruit."},

    {"id": "kaempferol", "name": "Kaempferol", "category": "polyphenol", "bioactive": "kaempferol", "cid": 5280863,
     "mechanism": "Antioxidant flavonol with anti-inflammatory and MAO-inhibiting activity; neuroprotective in models.",
     "targets": ["MAOA"], "benefit": "Antioxidant neuroprotection; mostly preclinical for cognition.",
     "dose": {"min": 100, "max": 500, "typical": 200, "unit": "mg"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["food-derived, low toxicity"]},
     "mechanism_tags": ["maoi-weak", "antioxidant"], "evidence_grade": "C", "dockable": True,
     "citations": ["Examine flavonols; Silva dos Santos 2021 review"],
     "summary": "A common antioxidant flavonol found across leafy greens and tea.",
     "sources": "Kale, spinach, broccoli, beans, tea, grapes."},

    {"id": "american-ginseng", "name": "American Ginseng (Cereboost)", "category": "herb", "bioactive": "ginsenosides (standardized extract)", "cid": None,
     "mechanism": "Ginsenosides modulate acetylcholine, GABA and glutamate systems; acutely improves working memory.",
     "targets": [], "benefit": "Replicated ACUTE working-memory and attention improvement (single 200 mg dose optimal).",
     "dose": {"min": 100, "max": 400, "typical": 200, "unit": "mg extract"},
     "safety": {"ul_us": None, "ul_efsa": None, "unit": "mg/day", "flags": ["interacts with warfarin (INR change)", "additive hypoglycemia with antidiabetics"]},
     "mechanism_tags": ["anticoagulant"], "evidence_grade": "B", "dockable": False,
     "citations": ["Scholey, Psychopharmacology 2010 PMID 20676609", "Ossoukhova 2015 PMID 25778987"],
     "summary": "North American ginseng root shown in repeated trials to give a quick, same-day boost to working memory and attention.",
     "sources": "American ginseng root (Panax quinquefolius)."},
]


def fetch_smiles(cids):
    """Batch-fetch ConnectivitySMILES from PubChem for a list of CIDs."""
    out = {}
    ids = ",".join(str(c) for c in cids)
    url = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{ids}/property/ConnectivitySMILES/JSON"
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = json.load(r)
        for p in data["PropertyTable"]["Properties"]:
            out[p["CID"]] = p.get("ConnectivitySMILES")
    except Exception as e:
        print("PubChem batch fetch failed, retrying singly:", e)
        for c in cids:
            try:
                u = f"https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/cid/{c}/property/ConnectivitySMILES/JSON"
                with urllib.request.urlopen(u, timeout=30) as r:
                    p = json.load(r)["PropertyTable"]["Properties"][0]
                    out[c] = p.get("ConnectivitySMILES")
                time.sleep(0.2)
            except Exception as e2:
                print(f"  ! CID {c} failed: {e2}")
    return out


def main():
    with open(PATH, encoding="utf-8") as f:
        data = json.load(f)
    existing = {c["id"] for c in data["compounds"]}

    cids = [c["cid"] for c in NEW if c["cid"]]
    smiles = fetch_smiles(cids)

    added, skipped = 0, []
    for c in NEW:
        if c["id"] in existing:
            skipped.append(c["id"]); continue
        s = smiles.get(c["cid"]) if c["cid"] else None
        if c["cid"] and not s:
            skipped.append(c["id"] + "(no SMILES)"); continue
        if s and Chem.MolFromSmiles(s) is None:
            skipped.append(c["id"] + "(invalid SMILES)"); continue
        c["smiles"] = s
        # order keys consistently
        data["compounds"].append(c)
        added += 1

    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"Added {added} compounds. Total now {len(data['compounds'])}.")
    if skipped:
        print("Skipped:", skipped)


if __name__ == "__main__":
    main()
