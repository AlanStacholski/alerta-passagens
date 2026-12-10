# ✈️ Alerta de Passagens Relâmpago → Telegram

Busca passagens a cada 15 minutos, compara com o histórico de preços de cada rota e manda
no seu Telegram quando aparece promoção. **100% gratuito**, roda 24h no GitHub Actions.

## Configuração (~10 minutos)

### 1. Token de preços (grátis)
1. Crie conta em https://www.travelpayouts.com (gratuito).
2. Vá em **Profile → API token** e copie o token.

### 2. Bot do Telegram (grátis)
1. No Telegram, abra **@BotFather** → `/newbot` → escolha um nome. Copie o **token**.
2. Abra uma conversa com seu bot novo e mande `oi`.
3. Abra no navegador `https://api.telegram.org/bot<SEU_TOKEN>/getUpdates`
   e copie o número em `"chat":{"id": ...}` → é o seu **chat id**.

### 3. GitHub (grátis, roda 24h)
1. Crie conta em https://github.com e um repositório novo (**público** = minutos ilimitados;
   privado também funciona, com 2.000 min/mês, suficiente).
2. Envie esta pasta inteira (botão **Add file → Upload files**, arraste tudo, inclusive `.github`).
3. Em **Settings → Secrets and variables → Actions → New repository secret**, crie:
   - `TRAVELPAYOUTS_TOKEN`
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
4. Aba **Actions** → *Alertas de passagens* → **Run workflow** para testar na hora.

Pronto. A partir daí roda sozinho a cada 2 horas.

## Filtros (`config.yaml`)
Edite direto no GitHub (ícone de lápis). Cada alerta aceita:

| Campo | Exemplo |
|---|---|
| `origem` | `[SAO, GRU, CWB]` |
| `destino.continentes` | `[europa, asia]` |
| `destino.regioes` | `[caribe, europa_ocidental]` (lista em `continentes.py`) |
| `destino.paises` | `[PT, IT, US]` |
| `destino.estados` | `[SC, BA, FL]` (lista em `estados_br.py`) |
| `destino.cidades` / `aeroportos` | `[LIS]` / `[CDG]` |
| `destino.excluir` | mesmo formato, para remover |
| `partida_de` / `partida_ate` | janela de datas de ida |
| `dias_min` / `dias_max` | duração (omita para só ida) |
| `dias_semana_ida` | `[5, 6]` = sexta e sábado |
| `max_escalas`, `somente_direto` | |
| `preco_maximo` | alerta sempre abaixo disso |
| `queda_minima_pct` | alerta quando cair X% abaixo do preço normal da rota |

## Como detecta "relâmpago"
O bot guarda os preços de cada rota em `dados/historico.json`. Depois de 3+ leituras,
avisa quando o preço cai abaixo da mediana pelo percentual definido. Nas primeiras
horas só o `preco_maximo` dispara alertas. O mesmo alerta não é repetido por 10 dias.

## Observações
- Os preços vêm da base da Aviasales (buscas reais recentes de usuários). Cada alerta traz
  um link para **conferir no Google Flights** antes de comprar.
- Rodar local: `pip install -r requirements.txt`, defina as 3 variáveis de ambiente e `python main.py`.

## 🖥️ Painel para editar os alertas (sem mexer no YAML)
Endereço: **https://alanstacholski.github.io/alerta-passagens/**

Ativar uma única vez: no repositório, **Settings → Pages → Source: Deploy from a branch →
Branch: `main` / pasta `/docs` → Save**. Depois de ~1 minuto o painel fica no ar.
No primeiro acesso ele pede uma chave do GitHub (as instruções aparecem na própria tela).
