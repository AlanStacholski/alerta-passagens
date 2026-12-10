"""Código IATA da cidade -> estado (UF). Brasil e EUA principais.
Adicione outras cidades aqui se precisar."""

_UF = {
    "SP": "SAO GRU CGH VCP RAO SJP PPB BAU MII",
    "RJ": "RIO GIG SDU CFB CAW",
    "MG": "BHZ CNF PLU UDI MOC IPN GVR JDF",
    "ES": "VIX",
    "PR": "CWB IGU LDB MGF",
    "SC": "FLN NVT JOI XAP CCM",
    "RS": "POA CXJ PFB",
    "DF": "BSB",
    "GO": "GYN",
    "MT": "CGB",
    "MS": "CGR",
    "BA": "SSA BPS IOS VDC LEC",
    "PE": "REC FEN PNZ",
    "CE": "FOR JJD JDO",
    "RN": "NAT",
    "PB": "JPA CPV",
    "AL": "MCZ",
    "SE": "AJU",
    "PI": "THE",
    "MA": "SLZ IMP",
    "PA": "BEL STM MAB",
    "AM": "MAO",
    "AP": "MCP",
    "RR": "BVB",
    "RO": "PVH",
    "AC": "RBR",
    "TO": "PMW",
    # EUA
    "FL": "MIA FLL MCO ORL TPA JAX",
    "NY": "NYC JFK LGA EWR",
    "CA": "LAX SFO SAN SJC",
    "NV": "LAS",
    "TX": "DFW HOU IAH AUS",
    "IL": "CHI ORD",
    "MASSACHUSETTS": "BOS",
    "GA": "ATL",
}

_MAPA = {c: uf for uf, cods in _UF.items() for c in cods.split()}


def estado_da_cidade(codigo: str) -> str:
    return _MAPA.get(codigo, "")
