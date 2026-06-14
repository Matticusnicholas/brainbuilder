"""One-shot: add plain-English `summary` + natural `sources` to every compound.

Goal: make the library approachable. "Resveratrol" sounds like a lab chemical until
you learn it's the stuff in grapes, red wine and peanuts. Run once:
    python scripts/enrich_descriptions.py
"""
import json
import os

HERE = os.path.dirname(__file__)
PATH = os.path.join(HERE, "..", "data", "compounds.json")

# id -> (plain-English summary, natural sources)
INFO = {
    "caffeine": ("The world's most popular stimulant — it blocks the brain's 'slow down' signal (adenosine) to make you feel alert and focused.",
                 "Coffee beans, tea leaves, cacao (chocolate), guarana, yerba mate."),
    "l-theanine": ("A calming amino acid that takes the jittery edge off caffeine while keeping you alert — the reason green tea feels focused, not frantic.",
                   "Green and black tea leaves; the mushroom Boletus badius."),
    "l-tyrosine": ("A building-block amino acid your body turns into dopamine and noradrenaline — the 'drive and focus' chemicals — especially useful under stress.",
                   "High-protein foods: cheese, soy, chicken, fish, eggs, nuts, beans."),
    "alpha-gpc": ("A highly absorbable form of choline that feeds your brain's acetylcholine, the main 'memory and learning' messenger.",
                  "Naturally present in milk and organ meats; concentrated in supplements (often from soy/sunflower)."),
    "citicoline": ("A choline compound that supports both acetylcholine (memory) and the building of brain-cell membranes.",
                   "Made naturally in every cell; dietary choline comes from eggs, liver, soy."),
    "creatine": ("The energy-buffer molecule athletes use for muscle — your brain uses it too, and it especially helps thinking when you're sleep-deprived.",
                 "Red meat and fish (herring, salmon, tuna); your body also makes it."),
    "5-htp": ("A direct precursor to serotonin, the mood and sleep chemical. Effective but interacts dangerously with antidepressants.",
              "Extracted from the seeds of the African plant Griffonia simplicifolia."),
    "sam-e": ("A molecule your body makes to 'methylate' (fine-tune) neurotransmitters; used for mood and joint health.",
              "Produced naturally in the body from the amino acid methionine; not abundant in food."),
    "acetyl-l-carnitine": ("An amino-acid derivative that shuttles fat into cells for energy and supports brain mitochondria and acetylcholine.",
                           "Red meat (especially lamb and beef), dairy; made naturally in the body."),
    "l-tryptophan": ("An essential amino acid from food that the body converts into serotonin and melatonin — the 'calm and sleepy' pathway.",
                     "Turkey, chicken, eggs, cheese, nuts, seeds, milk."),
    "bacopa": ("An Ayurvedic herb traditionally used to support memory — it works slowly over weeks, not as a quick hit.",
               "The creeping marsh plant Bacopa monnieri (water hyssop / brahmi), used in India for centuries."),
    "ginkgo": ("One of the oldest tree species on Earth; its leaf extract supports blood flow and is used for memory in older adults.",
               "Leaves of the Ginkgo biloba tree, a living fossil dating back ~270 million years."),
    "rhodiola": ("An 'adaptogen' herb from cold mountain regions, traditionally used to fight fatigue and stress.",
                 "The root of Rhodiola rosea (golden root / Arctic root), from Arctic and alpine areas."),
    "ashwagandha": ("A calming Ayurvedic adaptogen widely used to lower stress and anxiety; its name means 'smell of horse' (for its root's strength).",
                    "Root of Withania somnifera (Indian ginseng / winter cherry)."),
    "saffron": ("The world's most expensive spice — the same one in paella — with surprisingly strong evidence for mood, rivaling some antidepressants.",
                "The hand-picked red stigmas of the Crocus sativus flower."),
    "huperzine-a": ("A potent natural compound that strongly blocks the enzyme breaking down acetylcholine. Powerful — dose in micrograms and don't stack with cholinergics.",
                    "Extracted from the Chinese club moss Huperzia serrata (firmoss)."),
    "mucuna": ("A bean that's naturally rich in L-DOPA, the direct precursor to dopamine. Effectively a drug — interacts badly with MAOIs.",
               "Seeds of the velvet bean, Mucuna pruriens, a tropical legume."),
    "panax-ginseng": ("The classic energy-and-focus root of traditional Chinese medicine, used for memory and vitality.",
                      "The root of Panax ginseng (Asian/Korean ginseng)."),
    "lions-mane": ("An edible gourmet mushroom that looks like a white pom-pom and uniquely stimulates Nerve Growth Factor, helping brain cells grow.",
                   "The Hericium erinaceus mushroom (lion's mane / yamabushitake), found on hardwood trees."),
    "ergothioneine": ("A powerful antioxidant nicknamed the 'longevity vitamin' that the body actively pulls into the brain; low levels track with faster aging.",
                      "Mushrooms (especially oyster, king oyster, shiitake), and foods grown in mushroom-rich soil."),
    "cordycepin": ("The active molecule in cordyceps, a fungus traditionally used for energy and stamina.",
                   "The Cordyceps militaris / sinensis fungus (famous for growing on insect larvae)."),
    "curcumin": ("The bright-yellow pigment in curry spice — anti-inflammatory, but notoriously hard to absorb without black pepper.",
                 "Turmeric root (Curcuma longa), the spice that makes curry and mustard yellow."),
    "resveratrol": ("The famous antioxidant behind the 'red wine is good for you' headlines — it activates longevity genes and supports brain blood flow.",
                    "Grape skins, red wine, peanuts, blueberries, and Japanese knotweed (the main supplement source)."),
    "egcg": ("The main antioxidant in green tea, studied for brain protection and notably for cognition in Down syndrome.",
             "Green tea leaves (the most concentrated source); also white tea."),
    "anthocyanins": ("The deep blue-purple pigments in berries — among the best-evidenced food compounds for memory and brain aging.",
                     "Blueberries, blackberries, bilberries, black currants, purple grapes, red cabbage."),
    "sulforaphane": ("A compound your body makes when you chew raw broccoli; a master switch for the brain's antioxidant defenses.",
                     "Broccoli (especially broccoli sprouts), kale, cabbage, Brussels sprouts."),
    "berberine": ("A bright-yellow plant alkaloid best known for blood-sugar control (often compared to metformin), with emerging brain interest.",
                  "Roots and bark of barberry, goldenseal, Oregon grape, and tree turmeric."),
    "honokiol": ("A calming compound from magnolia bark that eases anxiety by gently tuning GABA — without the heavy sedation.",
                 "The bark and cones of magnolia trees (Magnolia officinalis), used in Chinese and Japanese medicine."),
    "urolithin-a": ("A compound your gut bacteria make from pomegranate; it triggers 'mitophagy' — cellular spring-cleaning of worn-out mitochondria.",
                    "Made by gut bacteria from ellagitannins in pomegranates, walnuts, and raspberries."),
    "vitamin-b6": ("An essential vitamin and the cofactor that lets your brain build serotonin, dopamine and GABA. Safe at normal doses; nerve damage if chronically overdone.",
                   "Poultry, fish, potatoes, chickpeas, bananas, fortified cereals."),
    "vitamin-b12": ("An essential vitamin critical for nerve insulation (myelin); deficiency causes real cognitive problems, common in vegans and older adults.",
                    "Animal foods only: meat, fish, eggs, dairy; fortified foods and supplements for plant-based diets."),
    "vitamin-d3": ("The 'sunshine vitamin' and a hormone with receptors throughout the brain; deficiency is widespread and linked to mood and cognition.",
                   "Made in skin from sunlight; oily fish, egg yolks, fortified milk."),
    "omega-3-dha": ("The essential fish-oil fats; DHA is a literal structural building block of your brain and synapses, EPA helps mood.",
                    "Oily fish (salmon, sardines, mackerel), fish oil, algae oil (vegan)."),
    "magnesium-l-threonate": ("A special magnesium form designed to reach the brain, where magnesium calms over-excited NMDA receptors and supports synapses.",
                              "Magnesium itself: leafy greens, nuts, seeds, whole grains, dark chocolate. The threonate form is made for absorption."),
    "zinc": ("An essential mineral packed into brain synapses; deficiency impairs cognition, but too much causes copper deficiency.",
             "Oysters (by far the richest), red meat, pumpkin seeds, beans, nuts."),
    "lithium-orotate": ("A trace dose of lithium — the same element in mood meds, far lower — studied for neuroprotection. Narrow safety margin; treat seriously.",
                        "Lithium is a natural trace element in some mineral spring water and soil; orotate is a delivery salt."),
    "phosphatidylserine": ("A fat that makes up your brain-cell membranes; supplementing supports memory in aging and blunts stress cortisol.",
                           "Once made from cow brain, now from soy and sunflower lecithin; small amounts in organ meats and fish."),
    "selenium": ("An essential trace mineral that powers key antioxidant enzymes; you only need a tiny amount and too much is toxic.",
                 "Brazil nuts (extremely rich — 1-2 covers a day), seafood, eggs, whole grains."),
    "taurine": ("A calming amino acid abundant in the brain and heart (yes, the one in energy drinks) with antioxidant and inhibitory effects.",
                "Meat, fish, shellfish; your body also makes it. (Not actually from bulls.)"),
    "glycine": ("The simplest amino acid; it's both a calming neurotransmitter and a required 'co-pilot' for the brain's NMDA learning receptors. Taken before bed it improves sleep.",
                "Gelatin, bone broth, collagen, meat, fish."),
    "nac": ("A supplement form of the amino acid cysteine that restocks glutathione, the body's master antioxidant; used in psychiatry and as an ER antidote.",
            "Made from the amino acid cysteine, found in high-protein foods; NAC itself is synthesized."),
    "inositol": ("A sugar-like molecule (once called vitamin B8) that relays signals inside brain cells; used for anxiety and mood.",
                 "Fruits, beans, grains, nuts; especially cantaloupe and citrus."),
    "pqq": ("A vitamin-like antioxidant that encourages cells to grow brand-new mitochondria — their power plants.",
            "Fermented soy (natto), parsley, green peppers, kiwi, green tea; trace amounts everywhere."),
    "uridine": ("A building block of RNA that helps construct brain-cell membranes; pairs synergistically with DHA and choline.",
                "Beer (a notable source), organ meats, fish, broccoli; sugar beets industrially."),
    "quercetin": ("A common plant pigment and antioxidant that helps clear out aged 'zombie' cells (senolytic).",
                  "Onions (especially red), apples, capers, kale, berries, green tea."),
    "pterostilbene": ("A close cousin of resveratrol from blueberries that the body absorbs much better and that crosses into the brain more easily.",
                      "Blueberries and grapes; the heartwood of certain trees."),
    "fisetin": ("A plant flavonoid and one of the most potent natural senolytics (clears aged cells), studied for brain aging.",
                "Strawberries (richest), apples, persimmons, grapes, onions, cucumbers."),
    "apigenin": ("The gentle relaxant in chamomile tea — it nudges the same GABA receptors as anti-anxiety meds, far more mildly.",
                 "Chamomile, parsley, celery, and many herbs."),
    "epicatechin": ("The flavanol in dark chocolate linked to better blood flow and memory (the dentate gyrus, a memory hub).",
                    "Cocoa and dark chocolate, green tea, apples, grapes."),
    "spermidine": ("A natural compound (first found in semen, hence the name) that triggers autophagy — cellular recycling tied to longevity.",
                   "Wheat germ (richest), aged cheese, soybeans (natto), mushrooms, peas."),
    "vinpocetine": ("A lab-modified derivative of a periwinkle compound, used for blood flow and cognition. Note: banned as a US supplement and unsafe in pregnancy.",
                    "Semi-synthetic, derived from vincamine in the lesser periwinkle plant (Vinca minor)."),
    "ganoderic-acid": ("One of the bitter triterpene compounds in reishi, the 'mushroom of immortality' of Chinese medicine.",
                       "The reishi mushroom (Ganoderma lucidum / lingzhi), grown on hardwood."),
    "betulinic-acid": ("A triterpene found in birch bark and chaga mushroom with anti-inflammatory and neuroprotective signaling.",
                       "Chaga mushroom, white birch bark, rosemary, many plants."),
    "vitamin-c": ("The classic immune-and-antioxidant vitamin; in the brain it's a cofactor for making noradrenaline and is concentrated heavily in neurons.",
                  "Citrus, bell peppers, strawberries, broccoli, kiwi, rosehips."),
    "thiamine": ("Vitamin B1, essential for turning food into brain energy; severe deficiency (e.g. in alcoholism) causes serious memory damage.",
                 "Whole grains, pork, legumes, seeds, nuts, fortified cereals."),
}


def main():
    with open(PATH, encoding="utf-8") as f:
        data = json.load(f)
    missing = []
    for c in data["compounds"]:
        info = INFO.get(c["id"])
        if not info:
            missing.append(c["id"])
            continue
        c["summary"], c["sources"] = info
    with open(PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"Enriched {len(data['compounds']) - len(missing)}/{len(data['compounds'])} compounds.")
    if missing:
        print("MISSING (no description):", missing)


if __name__ == "__main__":
    main()
