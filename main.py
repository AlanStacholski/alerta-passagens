"""Alerta de passagens em promoção relâmpago -> Telegram.

Fonte: API de dados gratuita da Travelpayouts (Aviasales).
Roda no GitHub Actions a cada 2 horas (grátis).
"""
import json
import os
import statistics
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path

import requests
import yaml

from continentes import continente, regiao
from estados_br import estado_da_cidade

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = Path(__file__).parent
HIST = BASE / "dados" / "historico.json"
ENVIADOS = BASE / "dados" / "enviados.json"
CIDADES_CACHE = BASE / "dados" / "cidades.json"

TP_TOKEN = os.environ.get("TRAVELPAYOUTS_TOKEN", "")
TG_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TG_CHAT = os.environ.get("TELEGRAM_CHAT_ID", "")
MANUAL = os.environ.get("MANUAL", "").lower() == "true"
API = "https://api.travelpayouts.com/aviasales/v3/prices_for_dates"


# ---------- utilidades ----------
def ler_json(p, padrao):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return padrao


def salvar_json(p, dados):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")


def carregar_cidades():
    """Lista oficial (gratuita) de cidades: código IATA -> país e nome."""
    if CIDADES_CACHE.exists() and time.time() - CIDADES_CACHE.stat().st_mtime < 7 * 86400:
        return ler_json(CIDADES_CACHE, {})
    r = requests.get("https://api.travelpayouts.com/data/pt/cities.json", timeout=60)
    r.raise_for_status()
    cidades = {
        c["code"]: {"pais": c.get("country_code", ""), "nome": c.get("name") or c.get("code")}
        for c in r.json()
    }
    salvar_json(CIDADES_CACHE, cidades)
    return cidades


def meses_entre(inicio: date, fim: date):
    d = inicio.replace(day=1)
    while d <= fim:
        yield d.strftime("%Y-%m")
        d = (d.replace(day=28) + timedelta(days=4)).replace(day=1)


def lista(v):
    if not v:
        return []
    return [str(x).strip().lower() for x in v]


# ---------- busca ----------
def buscar(origem, destino, mes_ida, ida_e_volta, moeda, direto):
    params = {
        "origin": origem,
        "departure_at": mes_ida,
        "currency": moeda,
        "sorting": "price",
        "direct": str(direto).lower(),
        "one_way": str(not ida_e_volta).lower(),
        "limit": 1000,
        "token": TP_TOKEN,
    }
    if destino:
        params["destination"] = destino
    for tentativa in range(3):
        try:
            r = requests.get(API, params=params, timeout=40)
            if r.status_code == 400:
                return []  # aeroporto/cidade sem dados nessa API
            r.raise_for_status()
            return r.json().get("data", []) or []
        except Exception as e:
            if tentativa == 2:
                print(f"  ! erro buscando {origem}->{destino or '*'} {mes_ida}: {e}")
            time.sleep(1 + tentativa * 2)
    return []


# ---------- filtros ----------
def passa_destino(voo, filtro, cidades):
    if not filtro:
        return True
    cidade = voo.get("destination", "")
    aeroporto = voo.get("destination_airport", "")
    pais = cidades.get(cidade, {}).get("pais", "")
    checks = {
        "aeroportos": aeroporto,
        "cidades": cidade,
        "estados": estado_da_cidade(cidade),
        "paises": pais,
        "regioes": regiao(pais),
        "continentes": continente(pais),
    }
    # estado/cidade/aeroporto marcados explicitamente valem mais que "excluir"
    for chave in ("aeroportos", "cidades", "estados"):
        if checks[chave] and checks[chave].lower() in lista(filtro.get(chave)):
            return True
    excluir = filtro.get("excluir", {}) or {}
    for chave, valor in checks.items():
        if valor and valor.lower() in lista(excluir.get(chave)):
            return False
    ativos = [k for k in checks if filtro.get(k)]
    if not ativos:
        return True
    return any(checks[k] and checks[k].lower() in lista(filtro[k]) for k in ativos)


def passa_datas(voo, a):
    ida = datetime.fromisoformat(voo["departure_at"][:19]).date()
    if ida < a["_de"] or ida > a["_ate"]:
        return False
    if a.get("dias_semana_ida"):
        if ida.isoweekday() not in a["dias_semana_ida"]:
            return False
    if voo.get("return_at"):
        volta = datetime.fromisoformat(voo["return_at"][:19]).date()
        dias = (volta - ida).days
        if a.get("dias_min") and dias < a["dias_min"]:
            return False
        if a.get("dias_max") and dias > a["dias_max"]:
            return False
    return True


def passa_nacional(voo, a, cidades):
    """Voo dentro do Brasil só vale se sair de uma das origens permitidas."""
    permitidas = lista(a.get("nacional_somente_de"))
    if not permitidas:
        return True
    destino_br = cidades.get(voo.get("destination", ""), {}).get("pais") == "BR"
    if not destino_br:
        return True
    return any(str(voo.get(c, "")).lower() in permitidas for c in ("origin", "origin_airport"))


# ---------- detecção de promoção ----------
def chave_rota(voo, ida_e_volta):
    return f'{voo["origin"]}-{voo["destination"]}-{"RT" if ida_e_volta else "OW"}'


def avaliar(voo, a, hist, ida_e_volta, precos_agora=()):
    preco = voo["price"]
    precos = hist.get(chave_rota(voo, ida_e_volta), []) + list(precos_agora)
    motivos = []
    if a.get("preco_maximo") and preco <= a["preco_maximo"]:
        motivos.append(f"abaixo do seu teto ({a['preco_maximo']})")
    queda = a.get("queda_minima_pct", 30)
    if len(precos) >= 3:
        mediana = statistics.median(precos)
        if preco <= mediana * (1 - queda / 100):
            pct = round(100 * (1 - preco / mediana))
            motivos.append(f"{pct}% abaixo do normal (mediana {mediana:.0f})")
    return motivos


def registrar(hist, voo, ida_e_volta):
    k = chave_rota(voo, ida_e_volta)
    hist.setdefault(k, []).append(voo["price"])
    hist[k] = hist[k][-60:]


# ---------- telegram ----------
def telegram(texto):
    if not (TG_TOKEN and TG_CHAT):
        print("--- (Telegram não configurado) ---\n" + texto)
        return
    requests.post(
        f"https://api.telegram.org/bot{TG_TOKEN}/sendMessage",
        json={"chat_id": TG_CHAT, "text": texto, "parse_mode": "HTML",
              "disable_web_page_preview": True},
        timeout=30,
    )


def link_google(voo):
    ida = voo["departure_at"][:10]
    volta = (voo.get("return_at") or "")[:10]
    return (f"https://www.google.com/travel/flights?q=Flights%20from%20{voo.get('origin_airport') or voo['origin']}"
            f"%20to%20{voo.get('destination_airport') or voo['destination']}%20on%20{ida}"
            + (f"%20returning%20{volta}" if volta else ""))


def formatar(voo, a, motivos, cidades, moeda):
    nome = lambda c: cidades.get(c, {}).get("nome", c)
    ida = voo["departure_at"][:10]
    volta = voo.get("return_at", "")[:10]
    escalas = voo.get("transfers", 0)
    link = "https://www.aviasales.com" + voo.get("link", "")
    google = link_google(voo)
    return (
        f"🔥 <b>{a['nome']}</b>\n"
        f"✈️ {nome(voo['origin'])} ({voo.get('origin_airport', voo['origin'])}) → "
        f"{nome(voo['destination'])} ({voo.get('destination_airport', voo['destination'])})\n"
        f"📅 {ida}" + (f" ↩ {volta}" if volta else " (só ida)") + "\n"
        f"💰 <b>{voo['price']} {moeda.upper()}</b> · {voo.get('airline', '')} · "
        f"{'direto' if escalas == 0 else f'{escalas} escala(s)'}\n"
        f"📉 {'; '.join(motivos)}\n"
        f'<a href="{link}">Ver oferta</a> · <a href="{google}">Conferir no Google Flights</a>'
    )


# ---------- principal ----------
def main():
    if not TP_TOKEN:
        sys.exit("Defina TRAVELPAYOUTS_TOKEN (veja o README).")
    cfg = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
    moeda = cfg.get("moeda", "brl")
    cidades = carregar_cidades()
    hist = ler_json(HIST, {})
    enviados = ler_json(ENVIADOS, {})
    limite = (datetime.now() - timedelta(days=10)).isoformat()
    enviados = {k: v for k, v in enviados.items() if v > limite}
    total = 0
    resumo_manual = []
    if MANUAL:
        telegram("🔎 Busca manual iniciada…")

    for a in cfg["alertas"]:
        if a.get("ativo") is False:
            continue
        a["_de"] = max(date.fromisoformat(str(a["partida_de"])), date.today())
        a["_ate"] = date.fromisoformat(str(a["partida_ate"]))
        ida_e_volta = bool(a.get("dias_min") or a.get("dias_max"))
        destinos_diretos = lista((a.get("destino") or {}).get("aeroportos")) + \
            lista((a.get("destino") or {}).get("cidades"))
        dest = a.get("destino") or {}
        amplo = any(dest.get(k) for k in ("continentes", "regioes", "paises", "estados"))
        consultas = [d.upper() for d in destinos_diretos]
        if amplo or not consultas:
            consultas.append(None)  # busca "qualquer destino" e filtra depois
        print(f"> {a['nome']}")
        melhores, todos = {}, {}
        tarefas = [(o.upper(), d, m) for o in lista(a["origem"]) for d in consultas
                   for m in meses_entre(a["_de"], a["_ate"])]
        with ThreadPoolExecutor(max_workers=8) as pool:
            resultados = pool.map(
                lambda t: buscar(t[0], t[1], t[2], ida_e_volta, moeda, a.get("somente_direto", False)),
                tarefas)
            for voos in resultados:
                for voo in voos:
                    if not passa_datas(voo, a) or not passa_destino(voo, a.get("destino"), cidades) \
                            or not passa_nacional(voo, a, cidades):
                        continue
                    if a.get("max_escalas") is not None and voo.get("transfers", 0) > a["max_escalas"]:
                        continue
                    k = chave_rota(voo, ida_e_volta)
                    todos.setdefault(k, []).append(voo["price"])
                    if k not in melhores or voo["price"] < melhores[k]["price"]:
                        melhores[k] = voo
        print(f"  {len(tarefas)} consultas, {len(melhores)} rotas")
        if MANUAL:
            resumo_manual.append((a, sorted(melhores.values(), key=lambda v: v["price"])[:3]))

        for k, voo in sorted(melhores.items(), key=lambda kv: kv[1]["price"]):
            motivos = avaliar(voo, a, hist, ida_e_volta, todos.get(k, []))
            pais = cidades.get(voo["destination"], {}).get("pais", "")
            meta = (cfg.get("metas_pais") or {}).get(pais)
            if ida_e_volta and meta and voo["price"] <= meta:
                motivos.append(f"abaixo da meta para {pais} ({meta})")
            registrar(hist, voo, ida_e_volta)
            id_alerta = f"{a['nome']}|{k}|{voo['departure_at'][:10]}|{voo['price']}"
            if motivos and id_alerta not in enviados:
                telegram(formatar(voo, a, motivos, cidades, moeda))
                enviados[id_alerta] = datetime.now().isoformat()
                total += 1
                if total >= cfg.get("max_alertas_por_execucao", 15):
                    break

    if MANUAL and total == 0:
        linhas = ["✅ Busca concluída: nenhuma promoção <b>nova</b>. Melhores preços agora:"]
        for a, voos in resumo_manual:
            linhas.append(f"\n<b>{a['nome']}</b>")
            if not voos:
                linhas.append("  (nenhum voo encontrado com esses filtros)")
            for v in voos:
                nome = lambda c: cidades.get(c, {}).get("nome", c)
                volta = (v.get("return_at") or "")[:10]
                linhas.append(f"  • {nome(v['origin'])} → {nome(v['destination'])} · {v['departure_at'][:10]}"
                              + (f" ↩ {volta}" if volta else "") + f" · <b>{v['price']} {moeda.upper()}</b>"
                              + f' · <a href="{link_google(v)}">Google Flights</a>')
        telegram("\n".join(linhas))
    elif MANUAL:
        telegram(f"✅ Busca concluída: {total} promoção(ões) enviada(s).")

    salvar_json(HIST, hist)
    salvar_json(ENVIADOS, enviados)
    print(f"Concluído: {total} alerta(s) enviado(s).")


if __name__ == "__main__":
    main()
