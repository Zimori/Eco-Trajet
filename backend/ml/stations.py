"""SNCF punctuality route labels -> UIC codes of the rail graph stations they stand for."""

from __future__ import annotations

# French stations only: the API never starts or ends a rail leg abroad.
# A label that names a city stands for each of its main-line stations.
# Labels mixing several terminals ("ALBI/RODEZ") are left out: their figure is not one route's.
STATION_UICS = {
    "AIX EN PROVENCE TGV": ("87319012",),
    "ANGERS SAINT LAUD": ("87484006",),
    "ANGOULEME": ("87583005",),
    "ANNECY": ("87746008",),
    "ARRAS": ("87342014",),
    "AURILLAC": ("87645002",),
    "AVIGNON TGV": ("87318964",),
    "BELLEGARDE (AIN)": ("87745000",),
    "BESANCON FRANCHE COMTE TGV": ("87300863",),
    "BORDEAUX ST JEAN": ("87581009",),
    "BORDEAUX-ST-JEAN": ("87581009",),
    "BREST": ("87474007",),
    "BRIANÇON": ("87763607",),
    "BÉZIERS": ("87781005",),
    "CERBERE": ("87785006",),
    "CHAMBERY CHALLES LES EAUX": ("87741009",),
    "CLERMONT-FERRAND": ("87734004",),
    "DIJON VILLE": ("87713040",),
    "DOUAI": ("87345009",),
    "DUNKERQUE": ("87281006",),
    "GRENOBLE": ("87747006",),
    "HENDAYE": ("87677005",),
    "LA ROCHELLE VILLE": ("87485003",),
    "LATOUR-DE-CAROL": ("87611483",),
    "LAVAL": ("87478404",),
    "LE CREUSOT MONTCEAU MONTCHANIN": ("87694109",),
    "LE MANS": ("87396002",),
    "LILLE": ("87223263", "87286005"),
    "LYON": ("87723197", "87722025"),
    "LYON PART DIEU": ("87723197",),
    "MACON LOCHE": ("87725705",),
    "MARNE LA VALLEE": ("87111849",),
    "MARSEILLE ST CHARLES": ("87751008",),
    "MARSEILLE-ST-CHARLES": ("87751008",),
    "METZ": ("87192039",),
    "MONTPELLIER": ("87688887", "87773002"),
    "MULHOUSE VILLE": ("87182063",),
    "NANCY": ("87141002",),
    "NANTES": ("87481002",),
    "NICE VILLE": ("87756056",),
    "NICE-VILLE": ("87756056",),
    "NIMES": ("87703975", "87775007"),
    "PARIS EST": ("87113001",),
    "PARIS LYON": ("87686006",),
    "PARIS MONTPARNASSE": ("87391003",),
    "PARIS NORD": ("87271007",),
    "PARIS-AUSTERLITZ": ("87547000",),
    "PARIS-BERCY": ("87686667",),
    "PERPIGNAN": ("87784009",),
    "POITIERS": ("87575001",),
    "QUIMPER": ("87474098",),
    "REIMS": ("87171009",),
    "RENNES": ("87471003",),
    "SAINT ETIENNE CHATEAUCREUX": ("87726000",),
    "ST MALO": ("87478107",),
    "ST PIERRE DES CORPS": ("87571240",),
    "STRASBOURG": ("87212027",),
    "TARBES": ("87671008",),
    "TOULON": ("87755009",),
    "TOULOUSE MATABIAU": ("87611004",),
    "TOULOUSE-MATABIAU": ("87611004",),
    "TOURCOING": ("87286542",),
    "TOURS": ("87571000",),
    "VALENCE ALIXAN TGV": ("87763029",),
    "VANNES": ("87476606",),
}


def station_pairs(origin: str, destination: str) -> list[str]:
    """Every "origin UIC-destination UIC" pair a route covers, empty when one end is not mapped."""
    return [
        f"{a}-{b}"
        for a in STATION_UICS.get(origin, ())
        for b in STATION_UICS.get(destination, ())
    ]
