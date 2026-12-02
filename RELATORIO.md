# Relatório

## Identificação

- **Nome**: Pedro Henrique Freitas Fleck
- **Cartão UFRGS:** 00233700

## Dados utilizados



1. **Dataset 1**: https://dadosabertos.poa.br/dataset/gercon-gerenciamento-de-consultas
    * **Descrição curta**: Conjuntos de dados do sistema de Gerenciamento de Consultas (GERCON). Lista as consultas com especialidades no Estado do Rio Grande do Sul, com dados entre 2017 e 2026 (incompleto).

## Código-fonte da visualização


- **Arquivo principal**: `gerar_visualizacao.py`

## Imagem da visualização gerada

![Visualização resultante](heatmap-consultas-poa.svg)

## Descrição da visualização

### Legenda (*caption*)

#### Gráfico da Variação Ano a Ano das Solicitações de Consultas com Especialidades em Porto Alegre
- O gráfico descreve a variação ano a ano das solicitações de consultas com especialistas **a serem realizadas em Porto Alegre** (independente do município de origem do paciente) através de um mapa de calor cujo eixo horizontal são os anos de 2018 (visto que demonstra a variação em relação ao ano anterior) a 2025 (2026 não foi incluido por estar incompleto, fazer relativo aos meses poderia gerar dados inconsistentes, visto que consultas de dezembro podem ter maior ou menor relevância em relação a outros meses) e o eixo vertical o top 14 das especialidades (somado a "outros").
- O mapa de calor usa intensidade de azul (variação positiva) e vermelho (variação negativa), usando a intensidade de saturação como marcador da intensidade da variação.
- Há, também, um destaque pontilhado, e com anos em negrito, de eventos importantes que ocorreram e reduziram consideravalmente a quantidade de consultas, sendo eles o começo da pandemia de Covid-19 no Brasil e a enchente de maio de 2024 em Porto Alegre.
- Em conjunto a isso, há um gráfico de barras horizontais demonstrando o volume total de consultas entre 2017 e 2025 como auxílio para comparar individualmente quantas consultas são feitas de cada especialidade.

### Conclusão demonstrada pela visualização

- O gráfico destaca, principalmente, que há um crescimento anual médio da quantidade total de consultas com especialidades, excetuando os anos excepcionais.
- É bem marcante, também, o quanto a Enchente e, especialmente, o começo da pandemia, afetaram as solicitações de consulta em Porto Alegre.
- Por fim, mostra, talvez inesperadamente, como especialidades como oftalmologia e fisioterapia são requisitadas, acima de ginecologia e cardiologia, que estão mais presentes no imaginário popular.
- À parte do que o gráfico em si mostra, creio que a escolha do heatmap foi superior a outras formas de visualização devido ao fato de que não há uma "competição" entre consultas, e, como um gráfico de linhas, área e afins somente serviria para destacar consultas se tornando mais relevantes que outras ao mesmo tempo que dificulta ver a própria variância, especialmente devido a muitas consultas terem uma quantidade similar de solicitações. A única vantagem de um gráfico como o de área seria para demonstrar mais claramente que há um crescimento geral da quantidade de consultas realizadas.