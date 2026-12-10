"""Mapa país (ISO-2) -> continente e região. Usado pelos filtros geográficos."""

_DADOS = {
    "america_do_sul": ("AR BO BR CL CO EC GY PY PE SR UY VE GF FK", "America do Sul"),
    "america_central": ("BZ CR SV GT HN NI PA", "America Central"),
    "caribe": ("AG BS BB CU DM DO GD HT JM KN LC VC TT AW CW SX BQ PR VI VG KY TC AI MS GP MQ BL MF", "Caribe"),
    "america_do_norte": ("US CA MX GL BM PM", "America do Norte"),
    "europa_ocidental": ("PT ES FR BE NL LU IE GB MC AD", "Europa"),
    "europa_central": ("DE AT CH LI PL CZ SK HU SI", "Europa"),
    "europa_norte": ("DK NO SE FI IS EE LV LT FO", "Europa"),
    "europa_sul": ("IT MT SM VA GR CY HR BA RS ME MK AL XK BG RO", "Europa"),
    "europa_leste": ("UA BY MD RU", "Europa"),
    "oriente_medio": ("TR AE SA QA KW BH OM YE IQ IR IL JO LB SY PS", "Asia"),
    "asia_central": ("KZ UZ TM KG TJ AF GE AM AZ MN", "Asia"),
    "sul_da_asia": ("IN PK BD LK NP BT MV", "Asia"),
    "sudeste_asiatico": ("TH VN KH LA MM MY SG ID PH BN TL", "Asia"),
    "leste_asiatico": ("CN JP KR KP TW HK MO", "Asia"),
    "norte_da_africa": ("EG LY TN DZ MA SD EH", "Africa"),
    "africa_subsaariana": ("ZA NA BW ZW ZM MZ MW TZ KE UG RW BI ET ER DJ SO SS CD CG GA CM CF TD NG NE GH CI SN ML BF GN GW SL LR TG BJ MR GM CV AO ST GQ MG MU SC KM LS SZ RE YT", "Africa"),
    "oceania": ("AU NZ FJ PG SB VU NC PF WS TO KI TV NR PW FM MH CK GU", "Oceania"),
}

PAIS_PARA_REGIAO = {}
PAIS_PARA_CONTINENTE = {}
for regiao, (paises, continente) in _DADOS.items():
    for p in paises.split():
        PAIS_PARA_REGIAO[p] = regiao
        PAIS_PARA_CONTINENTE[p] = continente.lower().replace(" ", "_")


def continente(pais: str) -> str:
    return PAIS_PARA_CONTINENTE.get(pais, "")


def regiao(pais: str) -> str:
    return PAIS_PARA_REGIAO.get(pais, "")
