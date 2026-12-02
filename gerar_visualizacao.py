"""Visualização das solicitações de consultas especializadas em Porto Alegre (2017–2025).

Gera um heatmap divergente da variação percentual ano a ano (% YoY) para as Top 14
especialidades médicas + categoria "Outros", acompanhado de um gráfico de barras
horizontais com o volume total acumulado no período.

Dependências (Python puro):
    pip install matplotlib numpy

Execução:
    python gerar_visualizacao.py
"""

from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

import matplotlib as mpl
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

# ==============================================================================
# 1. CONFIGURAÇÕES EDITÁVEIS
# ==============================================================================

BASE_DIR = Path(__file__).resolve().parent
PASTA_DADOS = BASE_DIR / "data"

# Arquivos de saída e cache (apague o CSV de cache caso altere filtros ou anos)
ARQUIVO_SAIDA = BASE_DIR / "heatmap-consultas-poa.svg"
ARQUIVO_CACHE = BASE_DIR / "dados_conjugados.csv"

# Período analisado (2026 foi excluído por conter apenas dados parciais)
ANOS = list(range(2017, 2026))
MUNICIPIO_FILTRO = "PORTO ALEGRE"
TOP_N = 14

# Anos iniciais consecutivos com menos de 5% do pico da própria especialidade
# são ocultados ("—") para evitar falsos saltos de entrada no sistema (ex.: Fisioterapia)
LIMIAR_ENTRADA = 0.05

# Saturação visual da escala divergente de cor (% YoY)
LIMITE_COR_YOY = 55.0

# Mapeamento dos nomes brutos do CSV para rótulos formatados em português
NOMES_EXIBICAO = {
    "OFTALMOLOGIA": "Oftalmologia",
    "FISIOTERAPIA": "Fisioterapia",
    "GINECOLOGIA": "Ginecologia",
    "CARDIOLOGIA": "Cardiologia",
    "ORTOPEDIA": "Ortopedia",
    "CIRURGIA GERAL": "Cirurgia Geral",
    "DERMATOLOGIA": "Dermatologia",
    "SAUDE MENTAL": "Saúde Mental",
    "OTORRINOLARINGOLOGIA": "Otorrinolaringologia",
    "UROLOGIA": "Urologia",
    "NEUROLOGIA": "Neurologia",
    "ONCOLOGIA": "Oncologia",
    "TRAUMATOLOGIA": "Traumatologia",
    "ODONTO ENDODONTIA": "Odonto Endodontia",
    "GASTROENTEROLOGIA": "Gastroenterologia",
    "OUTROS": "Outros",
}

# Paleta das barras laterais de volume total (14 cores distintas + cinza para "Outros")
CORES_BARRAS = [
    "#1f77b4", "#ff7f0e", "#009e73", "#d62728", "#7b2cbf",
    "#d4a017", "#00a6d6", "#e3378f", "#2e7d32", "#b84a14",
    "#3f51b5", "#7f8c1e", "#475569", "#9e1b52",
]
COR_OUTROS = "#94a3b8"


# ==============================================================================
# 2. FUNÇÕES AUXILIARES DE DADOS E FORMATAÇÃO
# ==============================================================================

def normalizar_nome(raw: str) -> str:
    """Remove espaços duplicados nas strings da coluna especialidademae."""
    return " ".join(raw.split())


def formatar_nome(raw: str) -> str:
    """Converte o código bruto da especialidade para o nome legível no gráfico."""
    limpo = normalizar_nome(raw)
    return NOMES_EXIBICAO.get(limpo, limpo.title())


def formatar_milhares(valor: float) -> str:
    """Formata valores grandes de forma compacta (ex.: 346242 -> '346k')."""
    if valor >= 1000:
        return f"{valor / 1000.0:,.0f}k".replace(",", ".")
    return f"{valor:.0f}"


def carregar_ou_agregar_dados(
    pasta_dados: Path, arquivo_cache: Path
) -> tuple[list[str], dict[str, list[int]], dict[str, int]]:
    """Lê o cache agregado ou processa diretamente os CSVs anuais em data/.

    Regras aplicadas na agregação:
    - Filtra apenas solicitações com municipio_residencia == PORTO ALEGRE.
    - Exclui 'INSUMOS ESTRATÉGICOS' (dispensação em farmácias, não consulta médica).
    - Mantém as Top 14 especialidades por volume total e agrupa as demais em 'OUTROS'.
    """
    if arquivo_cache.exists():
        nomes: list[str] = []
        series: dict[str, list[int]] = {}
        totais: dict[str, int] = {}
        with arquivo_cache.open("r", encoding="utf-8", newline="") as f:
            for row in csv.DictReader(f):
                sp = normalizar_nome(row["especialidademae"])
                nomes.append(sp)
                series[sp] = [int(row[str(ano)]) for ano in ANOS]
                totais[sp] = int(row["total"])
        return nomes, series, totais

    contagens: dict[str, dict[int, int]] = defaultdict(lambda: defaultdict(int))
    totais_gerais: dict[str, int] = defaultdict(int)

    for ano in ANOS:
        caminho_csv = pasta_dados / f"gercon_solicitacoes_{ano}.csv"
        if not caminho_csv.exists():
            raise FileNotFoundError(f"Arquivo de dados não encontrado: {caminho_csv}")

        with caminho_csv.open("r", encoding="utf-8", errors="replace") as f:
            cabecalho = f.readline().rstrip("\r\n").split(";")
            idx_esp = cabecalho.index("especialidademae")
            idx_mun = cabecalho.index("municipio_executante")

            for linha in f:
                colunas = linha.rstrip("\r\n").split(";")
                if len(colunas) <= max(idx_esp, idx_mun):
                    continue
                if colunas[idx_mun] != MUNICIPIO_FILTRO:
                    continue

                esp = normalizar_nome(colunas[idx_esp]) or "(VAZIO)"
                if "INSUMO" in esp:
                    # Remove insumos de diabetes retirados em farmácias distritais
                    continue

                contagens[esp][ano] += 1
                totais_gerais[esp] += 1

    ordenadas = sorted(totais_gerais.items(), key=lambda kv: kv[1], reverse=True)
    top_principais = ordenadas[:TOP_N]
    restantes = ordenadas[TOP_N:]

    nomes_top = [sp for sp, _ in top_principais]
    series = {sp: [contagens[sp][ano] for ano in ANOS] for sp in nomes_top}
    totais = {sp: tot for sp, tot in top_principais}

    series["OUTROS"] = [sum(contagens[sp][ano] for sp, _ in restantes) for ano in ANOS]
    totais["OUTROS"] = sum(series["OUTROS"])
    todos_nomes = nomes_top + ["OUTROS"]

    # Salva cache para tornar rápidas as próximas execuções ao editar o visual
    with arquivo_cache.open("w", encoding="utf-8", newline="") as f:
        campos = ["especialidademae", "total"] + [str(ano) for ano in ANOS]
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        for sp in todos_nomes:
            registro = {"especialidademae": sp, "total": totais[sp]}
            for ano, valor in zip(ANOS, series[sp]):
                registro[str(ano)] = valor
            writer.writerow(registro)

    return todos_nomes, series, totais


def mascarar_anos_iniciais(valores: list[int], limiar: float = LIMIAR_ENTRADA) -> np.ndarray:
    """Substitui por NaN os anos iniciais com volume < limiar * pico da especialidade."""
    arr = np.array(valores, dtype=float)
    pico = arr.max() if len(arr) > 0 else 0.0
    if pico <= 0:
        return arr

    corte = limiar * pico
    primeiro_valido = 0
    while primeiro_valido < len(arr) and arr[primeiro_valido] < corte:
        primeiro_valido += 1

    resultado = arr.copy()
    if primeiro_valido > 0:
        resultado[:primeiro_valido] = np.nan
    return resultado


def calcular_matriz_yoy(
    nomes: list[str], series: dict[str, list[int]]
) -> tuple[np.ndarray, list[list[str]]]:
    """Calcula a variação percentual ano a ano (YoY) para cada especialidade."""
    n_linhas = len(nomes)
    n_colunas = len(ANOS) - 1  # De 2018 a 2025 (comparando com o ano anterior)

    matriz = np.full((n_linhas, n_colunas), np.nan, dtype=float)
    textos: list[list[str]] = []

    for i, sp in enumerate(nomes):
        valores = (
            np.array(series[sp], dtype=float)
            if sp == "OUTROS"
            else mascarar_anos_iniciais(series[sp])
        )
        linha_txt: list[str] = []
        for j in range(n_colunas):
            anterior, atual = valores[j], valores[j + 1]
            if np.isnan(anterior) or np.isnan(atual) or anterior <= 0:
                linha_txt.append("—")
            else:
                pct = (atual - anterior) / anterior * 100.0
                matriz[i, j] = pct
                sinal = "+" if pct >= 0 else ""
                linha_txt.append(f"{sinal}{pct:.0f}%")
        textos.append(linha_txt)

    return matriz, textos


# ==============================================================================
# 3. GERAÇÃO DO GRÁFICO (HEATMAP + BARRAS DE VOLUME)
# ==============================================================================

def gerar_heatmap(
    nomes: list[str],
    series: dict[str, list[int]],
    totais: dict[str, int],
    arquivo_saida: Path,
) -> None:
    """Constrói e salva o gráfico final em SVG."""
    plt.rcParams.update(
        {
            "svg.fonttype": "none",  # Mantém textos como texto vetorial editável no SVG
            "font.family": "Inter",
            "figure.facecolor": "#ffffff",
            "axes.facecolor": "#ffffff",
            "text.color": "#111827",
            "xtick.color": "#4b5563",
            "ytick.color": "#4b5563",
        }
    )

    matriz_yoy, textos_celulas = calcular_matriz_yoy(nomes, series)
    anos_yoy = ANOS[1:]
    n_linhas, n_colunas = matriz_yoy.shape

    fig = plt.figure(figsize=(14.4, 8.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[3.6, 1.35], wspace=0.06)
    ax_heat = fig.add_subplot(gs[0, 0])
    ax_bar = fig.add_subplot(gs[0, 1])

    # Escala de cor divergente centrada em 0% (vermelho = queda, azul = crescimento)
    norm = mcolors.TwoSlopeNorm(
        vmin=-LIMITE_COR_YOY, vcenter=0.0, vmax=LIMITE_COR_YOY
    )
    cmap = mpl.colormaps["RdBu"].copy()
    cmap.set_bad(color="#f3f4f6")  # Cinza claro para células mascaradas ("—")

    matriz_plot = np.ma.masked_invalid(
        np.clip(matriz_yoy, -LIMITE_COR_YOY, LIMITE_COR_YOY)
    )
    ax_heat.imshow(matriz_plot, cmap=cmap, norm=norm, aspect="auto")

    # Eixo X no topo com destaque para anos de eventos críticos (2020 e 2024)
    ax_heat.set_xticks(np.arange(n_colunas))
    rotulos_x = [str(ano) for ano in anos_yoy]
    ax_heat.set_xticklabels(rotulos_x, fontsize=10)
    ax_heat.xaxis.tick_top()
    for lbl, ano in zip(ax_heat.get_xticklabels(), anos_yoy):
        if ano in (2020, 2024):
            lbl.set_fontweight("bold")
            lbl.set_color("#111827")

    # Eixo Y com ranking das Top 14 + "Outros" na última linha
    rotulos_y = [
        "Outros" if sp == "OUTROS" else f"{i + 1}. {formatar_nome(sp)}"
        for i, sp in enumerate(nomes)
    ]
    ax_heat.set_yticks(np.arange(n_linhas))
    ax_heat.set_yticklabels(rotulos_y, fontsize=11, color="#111827")
    ax_heat.get_yticklabels()[-1].set_fontweight("bold")
    ax_heat.get_yticklabels()[-1].set_color("#475569")
    ax_heat.set_ylim(n_linhas - 0.5, -0.5)

    # Valores numéricos dentro de cada célula com contraste automático
    for i in range(n_linhas):
        for j in range(n_colunas):
            val = matriz_yoy[i, j]
            if np.isnan(val):
                ax_heat.text(j, i, "—", ha="center", va="center", fontsize=9.0, color="#9ca3af")
            else:
                val_clip = np.clip(val, -LIMITE_COR_YOY, LIMITE_COR_YOY)
                cor_texto = "#ffffff" if abs(val_clip) > 30.0 else "#111827"
                ax_heat.text(
                    j,
                    i,
                    textos_celulas[i][j],
                    ha="center",
                    va="center",
                    fontsize=9.0,
                    fontweight="bold" if abs(val) >= 25.0 else "normal",
                    color=cor_texto,
                )

    # Grade branca separando as células
    ax_heat.set_xticks(np.arange(-0.5, n_colunas, 1), minor=True)
    ax_heat.set_yticks(np.arange(-0.5, n_linhas, 1), minor=True)
    ax_heat.grid(which="minor", color="#ffffff", linestyle="-", linewidth=1.6)
    ax_heat.tick_params(which="minor", bottom=False, left=False, top=False)
    for spine in ax_heat.spines.values():
        spine.set_visible(False)

    # Linha divisória separando as Top 14 da categoria agregada "Outros"
    ax_heat.axhline(n_linhas - 1.5, color="#64748b", linewidth=1.4, zorder=4)

    # Moldura tracejada destacando os anos de choque (2020 = col 2, 2024 = col 6)
    col_2020 = anos_yoy.index(2020)
    col_2024 = anos_yoy.index(2024)
    for col_idx in (col_2020, col_2024):
        rect = mpatches.Rectangle(
            (col_idx - 0.5, -0.5),
            1.0,
            n_linhas,
            fill=False,
            edgecolor="#374151",
            linewidth=1.4,
            linestyle="--",
            zorder=5,
        )
        ax_heat.add_patch(rect)

    ax_heat.text(
        col_2020,
        n_linhas - 0.5 + 0.18,
        "Início Pandemia\n de Covid-19",
        ha="center",
        va="top",
        fontsize=9.0,
        color="#374151",
        linespacing=1.15,
        clip_on=False,
    )
    ax_heat.text(
        col_2024,
        n_linhas - 0.5 + 0.18,
        "Enchentes RS",
        ha="center",
        va="top",
        fontsize=9.0,
        color="#374151",
        clip_on=False,
    )

    # Painel direito: barras horizontais de volume total (2017–2025)
    posicoes_y = np.arange(n_linhas)
    volumes = [totais[sp] for sp in nomes]
    cores = [
        COR_OUTROS if sp == "OUTROS" else CORES_BARRAS[i % len(CORES_BARRAS)]
        for i, sp in enumerate(nomes)
    ]
    volumes_principais = [v for sp, v in zip(nomes, volumes) if sp != "OUTROS"]
    limite_x = (max(volumes_principais) if volumes_principais else max(volumes)) * 1.24

    ax_bar.barh(posicoes_y, volumes, height=0.68, color=cores, alpha=0.86, edgecolor="none")
    ax_bar.axhline(n_linhas - 1.5, color="#cbd5e1", linewidth=1.1, zorder=2)
    ax_bar.set_ylim(n_linhas - 0.5, -0.5)
    ax_bar.set_xlim(0, limite_x)
    ax_bar.set_yticks([])
    ax_bar.xaxis.tick_top()
    ax_bar.xaxis.set_major_locator(mticker.FixedLocator([100000, 200000, 300000]))
    ax_bar.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: formatar_milhares(v)))
    ax_bar.tick_params(axis="x", labelsize=8.5)
    ax_bar.grid(axis="x", color="#e5e7eb", linestyle="-", alpha=0.7)
    for spine in ["right", "bottom", "left"]:
        ax_bar.spines[spine].set_visible(False)

    for i, (sp, vol) in enumerate(zip(nomes, volumes)):
        if sp == "OUTROS" and vol > limite_x:
            ax_bar.text(
                limite_x * 0.97,
                i,
                formatar_milhares(vol),
                va="center",
                ha="right",
                fontsize=9.0,
                color="#111827",
                fontweight="bold",
            )
        else:
            ax_bar.text(
                vol + limite_x * 0.025,
                i,
                formatar_milhares(vol),
                va="center",
                ha="left",
                fontsize=9.0,
                color="#374151",
                fontweight="bold" if i < 2 else "normal",
            )
    ax_bar.set_title("Volume total (2017 a 2025)", fontsize=10, fontweight="bold", pad=22, loc="left")

    fig.subplots_adjust(left=0.19, right=0.97, top=0.85, bottom=0.17)

    # Barra de legenda de cores (colorbar) alinhada à largura inteira do heatmap
    sm = mpl.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    pos_heat = ax_heat.get_position()
    cax = fig.add_axes([pos_heat.x0, 0.10, pos_heat.width, 0.020])
    cbar = fig.colorbar(sm, cax=cax, orientation="horizontal")
    cbar.set_ticks([-50, -25, 0, 25, 50])
    cbar.set_ticklabels(["≤ -50%", "-25%", "0%", "+25%", "≥ +50%"])
    cbar.ax.tick_params(labelsize=8.2)
    cbar.set_label(
        "Variação percentual em relação ao ano anterior",
        fontsize=9,
        color="#374151",
    )

    # Título e subtítulo centralizados sobre toda a figura
    fig.suptitle(
        "Variação Ano a Ano das Solicitações de Consultas com Especialidades em Porto Alegre",
        fontsize=14,
        fontweight="bold",
        x=0.5,
        ha="center",
        y=0.975,
    )
    fig.text(
        0.5,
        0.925,
        "Variação percentual anual por especialidade (2018–2025) e volume acumulado de solicitações, com destaque aos" \
        " impactos de 2020 e 2024 (2017–2025) — GERCON/RS",
        fontsize=10,
        color="#4b5563",
        ha="center",
    )

    fig.savefig(arquivo_saida, format="svg", bbox_inches="tight", facecolor="#ffffff")
    plt.close(fig)


def main() -> None:
    nomes, series, totais = carregar_ou_agregar_dados(PASTA_DADOS, ARQUIVO_CACHE)
    gerar_heatmap(nomes, series, totais, ARQUIVO_SAIDA)
    print(f"Visualização salva em: {ARQUIVO_SAIDA}")


if __name__ == "__main__":
    main()
