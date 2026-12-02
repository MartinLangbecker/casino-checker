"""
Shared constants for the casino-checker pipeline.
=================================================
Single source of truth for signet definitions, dish keywords and allergen sets.
Imported by signet_classifier, pdf_extractor, consistency, casino_core and
casino_report — kept dependency-free to avoid import cycles.
"""

# Sachbezugswert for meals (updated annually, see KBV Gastronomie §7).
SACHBEZUGSWERT = 4.60

# Canonical signet order, shared across all modules.
SIGNET_ORDER = ['VEGAN', 'VEGETARISCH', 'SCHWEIN', 'SCHWEIN+RIND', 'RIND', 'WILDFLEISCH', 'LAMM',
                'GEFLÜGEL', 'SCHWEIN+GEFLÜGEL', 'RIND+GEFLÜGEL', 'FISCH', 'KREBSTIERE',
                'FISCH+KREBSTIERE']

# Signets denoting meat or fish (used for category cross-checks).
MEAT_FISH_SIGNETS = frozenset({'SCHWEIN', 'SCHWEIN+RIND', 'RIND', 'WILDFLEISCH', 'LAMM', 'GEFLÜGEL',
                               'SCHWEIN+GEFLÜGEL', 'RIND+GEFLÜGEL', 'FISCH', 'KREBSTIERE',
                               'FISCH+KREBSTIERE'})

# Signets that carry no dietary conflict semantics and are skipped in checks/stats.
NON_DIET_SIGNETS = frozenset({'UNKNOWN', 'NACHHALTIG'})

# Console icons per finding confidence level.
CONFIDENCE_ICONS = {'high': '🔴', 'medium': '🟡', 'low': '⚪'}

# -----------------------------------------------------------------------------
# Dish keywords per meat/fish signet.
# Order matters for suggestion priority: the first matching signet wins in
# signet_for_keyword() (SCHWEIN before GEFLÜGEL before FISCH before KREBSTIERE
# before WILDFLEISCH before RIND).
# -----------------------------------------------------------------------------
SCHWEIN_KEYWORDS = ['schwein', 'speck', 'schinken', 'kasseler', 'bratwurst', 'bacon', 'pancetta',
                    'leberkäs', 'wiener würstchen', 'bockwurst', 'jagdwurst', 'mettwurst']
RIND_KEYWORDS = ['rind', 'beef', 'gulasch vom rind', 'rindfleisch']
GEFLÜGEL_KEYWORDS = ['pute', 'turkey', 'huhn', 'hähnchen', 'chicken', 'geflügel', 'ente', 'nuggets']
FISCH_KEYWORDS = ['fisch', 'lachs', 'seelachs', 'pangasius', 'forelle', 'thunfisch', 'kabeljau',
                  'dorsch', 'scholle', 'matjes', 'hering', 'fischragout',
                  'hoki', 'wels', 'rotbarsch', 'seehecht', 'kap-seehecht', 'saibling', 'zander',
                  'barsch', 'heilbutt', 'dorade', 'wolfsbarsch', 'tono', 'tonno']
# Krebs- und Weichtiere (Allergene b, n) tragen ein eigenes Signet.
KREBSTIERE_KEYWORDS = ['garnele', 'shrimp', 'scampi', 'krabbe', 'krebs', 'hummer', 'langustine',
                       'muschel', 'calamari', 'tintenfisch', 'kalmar', 'oktopus', 'meeresfrüchte',
                       'seafood']
# Wild: bewusst nur eindeutige Begriffe ('wild' allein träfe Wildreis, Wildkräuter;
# 'reh'/'hase' träfen Wörter wie Haselnuss).
WILDFLEISCH_KEYWORDS = ['hirsch', 'rehrücken', 'rehragout', 'rehgulasch', 'rehkeule', 'rehbraten',
                        'wildschwein', 'wildgulasch', 'wildragout', 'wildbraten', 'wildfleisch',
                        'damwild', 'rotwild', 'hasenrücken', 'hasenkeule', 'hasenragout',
                        'fasan', 'gämse']
# Lamm: nur zusammengesetzte Begriffe ('lamm' allein träfe Flammkuchen).
LAMM_KEYWORDS = ['lammfleisch', 'lammkeule', 'lammragout', 'lammgulasch', 'lammcurry', 'lammrücken',
                 'lammkotelett', 'lammhaxe', 'lammburger', 'lammbraten', 'lammsteak', 'lammfilet',
                 'lammspieß', 'lammhack', 'lammgeschnetzeltes', 'hammel']

# Combined signets: a dish needs a keyword of at least one of the listed groups.
COMBINED_SIGNET_KEYWORDS = {
    'FISCH+KREBSTIERE': (FISCH_KEYWORDS, KREBSTIERE_KEYWORDS),
    'SCHWEIN+GEFLÜGEL': (SCHWEIN_KEYWORDS, GEFLÜGEL_KEYWORDS),
    'RIND+GEFLÜGEL': (RIND_KEYWORDS, GEFLÜGEL_KEYWORDS),
}

# Keyword → signet mapping. Suggestion priority follows insertion order.
SIGNET_KEYWORDS = {
    'SCHWEIN': SCHWEIN_KEYWORDS,
    'GEFLÜGEL': GEFLÜGEL_KEYWORDS,
    'FISCH': FISCH_KEYWORDS,
    'KREBSTIERE': KREBSTIERE_KEYWORDS,
    'WILDFLEISCH': WILDFLEISCH_KEYWORDS,
    'LAMM': LAMM_KEYWORDS,
    'RIND': RIND_KEYWORDS,
}

# Dairy/animal-product keywords that conflict with a VEGAN signet.
VEGAN_CONFLICTS = ['joghurt', 'yoghurt', 'käse', 'cheese', 'sahne', 'butter', 'quark',
                   'schmand', 'gouda', 'mozzarella', 'parmesan', 'frischkäse', 'hirtenkäse',
                   'feta', 'honig', 'honey', 'mayo', 'mascarpone', 'crème fraîche',
                   'hartkäse', 'blauschimmelkäse', 'ziegenkäse']

# -----------------------------------------------------------------------------
# Allergen codes (as declared in the PDFs).
# -----------------------------------------------------------------------------
DAIRY_ALLERGENS = frozenset({'g', 'g1'})
EGG_ALLERGENS = frozenset({'c'})
# Fisch (d), Krebstiere (b) und Weichtiere (n) sind tierische Allergene, die
# vegan UND vegetarisch ausschließen. Empfehlung daher FISCH-Signet (bzw.
# KREBSTIERE, wenn nur b/n deklariert sind).
MARINE_ALLERGENS = frozenset({'b', 'd', 'n'})

# -----------------------------------------------------------------------------
# Zusatzstoff-Codes (Zusatzstoffe, as declared in the PDFs).
# Relevant nur für die VEGAN-Prüfung.
# -----------------------------------------------------------------------------
# Zusatzstoff 18 / 18.1–18.5 = Molkereiprodukt (Milcheiweiß, Milchpulver,
# Molkenpulver, Milch, Sahne) → eindeutig nicht vegan. Milch muss dabei nicht
# zwingend als Allergen g deklariert sein, daher separater Indikator.
DAIRY_ADDITIVES = frozenset({'18', '18.1', '18.2', '18.3', '18.4', '18.5'})

# Zusatzstoff 7 = gewachst. Wachs kann tierisch (Bienenwachs, Schellack) oder
# pflanzlich (Carnauba) sein → kein sicherer Nicht-Vegan-Beweis, nur Prüfhinweis.
WAX_ADDITIVE = frozenset({'7'})
