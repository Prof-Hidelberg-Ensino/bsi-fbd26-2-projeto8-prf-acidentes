<div align="center">

# Acidentes em Rodovias Federais — Nordeste

**Modelagem e análise de ocorrências de trânsito nas rodovias federais.**

![Projeto](https://img.shields.io/badge/Projeto-Acadêmico-2563eb?style=flat-square)
![Semestre](https://img.shields.io/badge/Semestre-2026.2-64748b?style=flat-square)

**Fundamentos de Bancos de Dados — FBD · Equipe 08**  
Bacharelado em Sistemas de Informação — UFRPE/UAST  
Professor: [Prof. Hidelberg O. Albuquerque](https://github.com/Prof-Hidelberg-Ensino)

[Visão geral](#visão-geral) • [Resultados](#resultados) • [Materiais](#materiais) • [Documentação](#documentação-e-apresentações) • [Execução](#como-executar) • [Equipe](#equipe) • [Licenciamento](#licença-e-distribuição)
</div>

---

## Visão geral

Modelagem e análise de ocorrências de trânsito nas rodovias federais. Projeto acadêmico com dados públicos, voltado à organização relacional e à exploração de informações do domínio.

### Objetivos

- Investigar concentração espacial, gravidade e características dos acidentes após tratamento e validação de coordenadas.
- Documentar o modelo de dados e os procedimentos de tratamento.
- Disponibilizar os resultados e materiais acadêmicos para consulta, respeitando as condições de uso dos dados.

## Resultados

Indicadores documentados pela equipe no README anterior (não auditados independentemente).

<div align="center">
<table>
  <tr>
    <td align="center" width="200"><h3>🗃️</h3><h2>4.423.078</h2>Linhas brutas nacionais</td>
    <td align="center" width="200"><h3>📋</h3><h2>674.992</h2>Acidentes únicos nacionais</td>
    <td align="center" width="200"><h3>📊</h3><h2>10</h2>Arquivos anuais</td>
  </tr>
</table>
</div>

> [!NOTE]
> Este projeto foi desenvolvido para fins acadêmicos e possui caráter experimental.

## Materiais

### Fontes de dados

| Fonte / responsável | Cobertura | Acesso | Condições |
|---|---|---|---|
| Polícia Rodoviária Federal / Dados Abertos | Base nacional 2017–2026; modelo analítico direcionado ao Nordeste. | [Portal oficial](https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf) | NI |

> [!IMPORTANT]
> Os dados utilizados estão sujeitos às condições de uso e distribuição estabelecidas pelas fontes originais.

### Ferramentas

![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-336791?style=flat-square)
![Metabase](https://img.shields.io/badge/Metabase-509EE3?style=flat-square&logo=metabase&logoColor=white)

## Documentação e apresentações

| Material | Acesso |
|---|---|
| DER (V1, V2, V3) | [V1](docs/modelagem/V1/DER_PRF.png) · [V2](docs/modelagem/V2/DER_PRF_V2.png) · [V3](docs/modelagem/V3/DER.png) |
| Dicionário de dados | [V1](docs/modelagem/V1/dicionario_de_dados_der-mer.pdf) · [V3](docs/modelagem/V3/dicionario_de_dados_v4-1.pdf) |
| Schema | [sql/schema.sql](sql/schema.sql) |
| Dump / backups | [data/dump/](data/dump/) (ver [DOCS_BACKUP.md](data/dump/DOCS_BACKUP.md)) |
| Slides etapa 1 | [v1](docs/apresentacoes/Slides%20do%20projeto%20FBD%20-%201%C2%AA%20etapa.pdf) · [v2](docs/apresentacoes/Slides%20do%20projeto%20FBD%20-%201%C2%AA%20etapa_v2.pdf) |
| Slides etapa 2 | [Acessar](docs/apresentacoes/SLIDES%20Fase%202.pdf) |
| Vídeo etapa 2 | [Acessar](https://youtu.be/Nu18L4W3T5Q) |
| Slides finais (pitch) | [Acessar](docs/apresentacoes/Pitch_FBD_Rodovias_mais_perigosas_do_Nordeste.pdf) |
| Painel (Metabase) | [consultas](dashboard/consultas/) · [capturas](dashboard/capturas/) · [exportações](dashboard/exportacoes/) |
| Histórico | [README original](docs/historico/README-original.md) · [mudanças E1→E2](docs/historico/E1_TO_E2-mudanca.md) · [MUDANCAS_REORGANIZACAO.md](MUDANCAS_REORGANIZACAO.md) |

## Estrutura do repositório

```text
.
├── Api/prf/                            # API Java (Spring/Maven)
├── Base_Dados_Originais/               # zip dos dados originais (LFS)
├── Tabela_de_Staging-Organizados_Parcialmente/  # zip da staging (LFS)
├── dashboard/                          # consultas SQL, capturas e exportações do Metabase
├── data/dump/                          # dumps e backups PostgreSQL
├── docs/
│   ├── apresentacoes/                  # slides e pitch
│   ├── historico/                      # README original, mudanças E1→E2
│   └── modelagem/{V1,V2,V3}/           # DER e dicionários de dados
├── normalizacao/
│   ├── malhas_de_normalizacao/         # malhas geográficas (SNV, municípios, UOPs)
│   └── script_normalizacao/            # scripts e relatórios de normalização geodésica
├── scripts/                            # criar_banco_acidentes.py, carga_staging_prf.py
├── sql/schema.sql
├── LICENSE.md
├── MUDANCAS_REORGANIZACAO.md
└── README.md
```

## Como executar

```bash
git clone https://github.com/Prof-Hidelberg-Ensino/bsi-fbd26-2-projeto8-prf-acidentes.git
cd bsi-fbd26-2-projeto8-prf-acidentes
```


Consultar [sql/schema.sql](sql/schema.sql) e os dumps em [data/dump/](data/dump/); scripts de carga em [scripts/](scripts/) e normalização em [normalizacao/script_normalizacao/](normalizacao/script_normalizacao/).

> [!TIP]
> Consulte os materiais técnicos para detalhes de carga e configuração. Não utilize credenciais reais em arquivos versionados.

## Uso de IA

A equipe registra apoio de Claude e Gemini na validação geoespacial, modelagem, documentação e carga. Preservar o registro detalhado no histórico técnico.

## Limitações e desafios

Granularidade original por pessoa; deduplicação por ano e acidente. Contagens não equivalem a risco por quilômetro ou por fluxo de veículos; 2026 pode ser parcial.

## Equipe

<table>
  <tr>
    <td align="center" width="180"><a href="https://github.com/EricoPiresCorreia"><img src="https://github.com/EricoPiresCorreia.png?size=120" width="90" alt="Foto de Érico Pires"></a><br><strong>Érico Pires</strong><br><sub>Slides e DER</sub><br><a href="https://github.com/EricoPiresCorreia">GitHub</a> · <a href="https://www.linkedin.com/in/ericopires/">LinkedIn</a></td>
    <td align="center" width="180"><a href="https://github.com/EverthonNOG"><img src="https://github.com/EverthonNOG.png?size=120" width="90" alt="Foto de João Everthon"></a><br><strong>João Everthon</strong><br><sub>Validação geoespacial e painel</sub><br><a href="https://github.com/EverthonNOG">GitHub</a></td>
    <td align="center" width="180"><a href="https://github.com/Walandro148"><img src="https://github.com/Walandro148.png?size=120" width="90" alt="Foto de Julio Cezar"></a><br><strong>Julio Cezar</strong><br><sub>Slides e vídeo</sub><br><a href="https://github.com/Walandro148">GitHub</a></td>
  </tr>
  <tr>
    <td align="center" width="180"><a href="https://github.com/kauan-teles"><img src="https://github.com/kauan-teles.png?size=120" width="90" alt="Foto de Kauã Teles"></a><br><strong>Kauã Teles</strong><br><sub>Carga, DER e dicionário</sub><br><a href="https://github.com/kauan-teles">GitHub</a> · <a href="https://www.linkedin.com/in/kauan-henrique-teles/">LinkedIn</a></td>
    <td align="center" width="180"><a href="https://github.com/marialiciacs"><img src="https://github.com/marialiciacs.png?size=120" width="90" alt="Foto de Maria Alícia"></a><br><strong>Maria Alícia</strong><br><sub>Perguntas e roteiro</sub><br><a href="https://github.com/marialiciacs">GitHub</a></td>
  </tr>
</table>

## Licença e distribuição

[![Licença](https://img.shields.io/badge/Licença-CC_BY--NC_4.0-lightgrey?style=flat-square&logo=creativecommons)](https://creativecommons.org/licenses/by-nc/4.0/deed.pt-br)

Todos os itens deste repositório — código-fonte, scripts, dados tratados, resultados, documentação e demais artefatos — são licenciados sob **Creative Commons Atribuição-NãoComercial 4.0 Internacional (CC BY-NC 4.0)**, com atribuição de autoria. Texto completo em [LICENSE.md](LICENSE.md).

> [!IMPORTANT]
> Dados e materiais de terceiros permanecem sujeitos às condições de suas respectivas fontes.

## Como citar

Érico Pires; João Everthon; Julio Cezar; Kauã Teles; Maria Alícia. **Acidentes em Rodovias Federais — Nordeste**. Projeto acadêmico de Fundamentos de Bancos de Dados, sob orientação do Prof. Hidelberg O. Albuquerque. UFRPE/UAST, 2026.

---
<div align="center">
<sub>Projeto acadêmico desenvolvido no âmbito das atividades de ensino.</sub>
</div>
