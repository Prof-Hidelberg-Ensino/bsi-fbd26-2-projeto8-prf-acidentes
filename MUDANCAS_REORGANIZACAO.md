# Mudanças da reorganização (2026-12)

Nada foi excluído. Movimentações com `git mv` (histórico preservado). Nenhum script foi executado.

## (a) Movimentações origem -> destino

| Origem | Destino |
|---|---|
| `organizacao_dos_dados/V1/*` | `docs/modelagem/V1/` |
| `organizacao_dos_dados/V2/*` | `docs/modelagem/V2/` |
| `organizacao_dos_dados/V3/*` | `docs/modelagem/V3/` |
| `tabela_do_modelo/schema.sql` | `sql/schema.sql` |
| `tabela_do_modelo/backup_acidente_brasil.backup` | `data/dump/backup_acidente_brasil.backup` |
| `tabela_do_modelo/backup_acidente_brasil.dump` | `data/dump/backup_acidente_brasil.dump` |
| `Backup/DOCS_BACKUP.md` | `data/dump/DOCS_BACKUP.md` |
| `Backup/acidentes_nordeste_04-11-2026_20:19:34.backup` | `data/dump/` (nome mantido, contém ':') |
| `Backup/acidentes_nordeste_geo_normalizado_06-11-2026_01:02:49.backup` | `data/dump/` (nome mantido, contém ':') |
| `Slides_apresentacao/*.pdf` (3 arquivos) | `docs/apresentacoes/` |
| `Pitch_FBD_Rodovias_mais_perigosas_do_Nordeste.pdf` | `docs/apresentacoes/` |
| `Mudanças/E1_TO_E2-mudanca.md` | `docs/historico/E1_TO_E2-mudanca.md` |
| `sql_add_scripts/criar_banco_acidentes.py`, `carga_staging_prf.py` | `scripts/` |
| `README.md` (cópia) | `docs/historico/README-original.md` |

Não movidos (intencional): `Api/`, `dashboard/`, `normalizacao/` (especializados) e `Base_Dados_Originais/`, `Tabela_de_Staging-Organizados_Parcialmente/` (zips sob LFS no `.gitattributes`; mover exigiria alterar padrões LFS). `.gitattributes` não foi alterado. Pastas antigas vazias foram removidas com `rmdir` (git não as versiona).

## (b) Edições de conteúdo

- `README.md`: substituído pelo novo README (fonte do diagnóstico). Ajustados: tabela "Documentação e apresentações" (links para novos caminhos; slides finais agora apontam para o PDF local em vez do link de user-attachments; dump aponta para `data/dump/`), árvore "Estrutura do repositório" e frase de "Como executar". Marcadores `[PENDÊNCIA]` e `[LICENÇA ESCOLHIDA PELA EQUIPE]` mantidos. Todos os links relativos conferidos.
- Scripts `.py`: nenhum caminho interno dependia dos locais movidos; sem edição. Sintaxe validada (ast), sem execução.

## (c) Dúvidas para o professor/equipe

1. O README original apontava `tabela_do_modelo/tabela_populada.dump`, que não existe; usei `backup_acidente_brasil.dump`/`.backup` (confirmar qual é o dump "populado" oficial e se `.backup` e `.dump` são idênticos; ambos têm 66 MB).
2. Nomes com ':' em `data/dump/*.backup` quebram checkout no Windows. Não renomeados; sugerir renomear (ex.: `20-19-34`) e atualizar `DOCS_BACKUP.md`.
3. `normaliza_br_km.py` e `normalizacao_geodesica_de_dados_imprecisos.py` têm caminho padrão absoluto de máquina local para `rodovias_Geo.json` (e `normalizacao/rodovias_Geo.json`, hoje em `normalizacao/malhas_de_normalizacao/`). Não alterado (passar `--geojson`); decidir se corrige o default.
4. Decidir se zips LFS e `normalizacao/` devem ir para `data/` (exige ajustar `.gitattributes`).
5. Separar indicadores nacionais dos resultados Nordeste e documentar IA: pendente da equipe. Licenças (LICENSES/): pendente do professor.
6. `data/dump/` tem ~190 MB de binários (fora do LFS): avaliar tamanho para o GitHub.
7. `docs/historico/README-original.md` mantém links antigos (quebrados) por ser histórico.

## (d) Alertas de segurança

- `scripts/carga_staging_prf.py`: valor padrão genérico de senha ("admin") no código; apenas sinalizado.
- Dumps `.backup`/`.dump` em `data/dump/`: contêm dados de acidentes com pessoas (podem ter dados pessoais/sensíveis); revisar antes de publicar.
- Caminho local com nome de usuário da máquina em dois scripts de `normalizacao/` (dado pessoal incidental).
- Demais strings `user:senha@localhost` são exemplos genéricos em docstrings.

## (e) Segunda rodada (decisões do professor, 2026-12)
| Origem | Destino |
|---|---|
| data/dump/acidentes_nordeste_04-11-2026_20:19:34.backup | data/dump/acidentes_nordeste_04-11-2026_20-19-34.backup |
| data/dump/acidentes_nordeste_geo_normalizado_06-11-2026_01:02:49.backup | data/dump/acidentes_nordeste_geo_normalizado_06-11-2026_01-02-49.backup |

- ':' trocado por '-' nos dois nomes (compatibilidade com Windows); conteúdo inalterado; padrão de nome atualizado em data/dump/DOCS_BACKUP.md.
- data/dump/*.backup e *.dump (~196 MB) passam a LFS (.gitattributes). Os blobs antigos permanecem no histórico (não reescrito).
- Dump oficial: não definido. README cita os dois (backup_acidente_brasil.backup e .dump, arquivos diferentes, mesmo tamanho); pendência de confirmação com a equipe.

## (z) Licença (decisão do professor, 2026-12)
- Adotada a CC BY-NC 4.0 para TODOS os itens (código e demais artefatos), a partir de `modelo_LICENSE.md` adaptado (o modelo previa MIT para o código; substituída pela CC BY-NC 4.0).
- Novo `LICENSE.md` na raiz; seção "Licença e distribuição" do README reescrita; marcadores `[LICENÇA ESCOLHIDA PELA EQUIPE]` e `[PENDÊNCIA: adicionar pasta LICENSES]` resolvidos. Pasta `LICENSES/` não é necessária.

## (zz) Pendências do README resolvidas (decisão do professor, 2026-12)
- Equipe: nomes, GitHub, LinkedIn e fotos (avatar público do GitHub) preenchidos a partir de `equipes.md`; contribuições mantidas apenas onde já constavam no README anterior (demais omitidas). Seção "Como citar" atualizada com os nomes da equipe.
- Removidos: badge "Status" (A validar/Em desenvolvimento), linha "Outros slides / vídeo da etapa 2", comentários de revisão e marcadores `[PENDÊNCIA: ...]`. Condições da fonte e data de extração: `NI` (não informado).
- Os alunos não farão novas modificações; os demais itens "pendentes" deste arquivo (seções c/d/e) permanecem apenas como registro histórico.
