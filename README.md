# Fase 01 — Descoberta e Requisitos

**Projeto 08: Acidentes em Rodovias Federais Brasileiras**
Fundamentos de Banco de Dados — UAST/UFRPE — 2026.2
Equipe 8: João Everthon, Kauã Henrique, Maria Alícia, Érico Pires, Julio Cezar

---

## 1. Identificação e descrição da fonte

**Fonte:** Polícia Rodoviária Federal — Dados Abertos
[gov.br/prf — dados abertos](https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf)

**Obtenção:** download em lote. A PRF publica um `.zip` por ano, cada um com um `.csv`. Não há API pública para esse conjunto, então a aquisição é por arquivo, dentro do que o projeto permite.

**Conjunto escolhido:** "Agrupados por pessoa — todas as causas e tipos de acidentes". Dos três conjuntos publicados por ano, é o único que mantém a causa completa do acidente sem perder o detalhe de pessoa e veículo.

| Característica | Valor |
|---|---|
| Anos | 2017 a 2026 (10 arquivos) |
| Linhas brutas | 4.423.078 (1 por pessoa envolvida) |
| Acidentes únicos | 674.992 |
| Formato | CSV, separador `;`, Latin-1, decimal misto entre anos |
| UFs cobertas | 27 |

**Dicionário inicial:**

| Coluna | Descrição |
|---|---|
| `id` | Identificador do acidente (repete por pessoa envolvida) |
| `data_inversa`, `horario` | Data e hora |
| `uf`, `br`, `km`, `municipio` | Localização |
| `causa_acidente`, `tipo_acidente`, `classificacao_acidente` | Causa, tipo e gravidade |
| `condicao_metereologica`, `fase_dia`, `tracado_via` | Condições da via e do ambiente |
| `latitude`, `longitude` | Coordenada geográfica |
| `mortos`, `feridos_leves`, `feridos_graves`, `ilesos` | Vítimas |
| `id_veiculo`, `tipo_veiculo`, `marca` | Veículo envolvido |

---

## 2. Análise preliminar

### 2.1 Problemas encontrados

| # | Problema | Tratamento |
|---|---|---|
| 1 | Granularidade por pessoa, não por acidente | Dedupe por `(ano, id)` |
| 2 | `id` não é único entre anos | Chave composta `(ano, id)` |
| 3 | Decimal misto: alguns anos usam vírgula, outros ponto | Parser corrigido |
| 4 | Acidentes com coordenada exata repetida entre si | Investigado (ver 2.2); não é predominantemente erro |

O problema 3 foi o mais custoso de encontrar. O primeiro parser removia todo ponto, assumindo separador de milhar. Isso corrompia os anos que usam ponto decimal e inflava o indicador de "coordenada fora do Brasil" de ~0,01% (real) para ~10,8%. A correção passou a tratar ponto como separador de milhar apenas quando há vírgula na mesma string confirmando o formato BR.

### 2.2 Validação da coordenada

O subtema depende de lat/long para localizar acidentes por trecho, então a qualidade da coordenada foi testada antes de qualquer compromisso com ela, em vez de assumida por existir na planilha.

**Método:** correlação de Spearman entre a diferença de KM declarado e a distância geodésica real (haversine) entre pares de acidentes, dentro de janelas de 50 km por rodovia/UF. Se a coordenada acompanha a posição na via, KM e distância crescem juntos.

**Duas correções feitas no caminho:**

- *Parsing decimal* (já descrito em 2.1).
- *Metodologia do teste*: a primeira versão comparava só pontos consecutivos, resultado dominado por ruído de medição em diferenças pequenas de KM. Validado contra dado sintético de trajetória conhecida, devolveu 0,085 onde o real era 0,994. Corrigido comparando todos os pares dentro da janela, não só vizinhos; revalidado contra o mesmo dado sintético (0,994, correto).

**Resultado, aplicado aos dados reais do Nordeste:** consistência forte tanto no grupo de coordenada única quanto no de coordenada repetida (classificação "forte" pelo critério adotado, ≥ 0,70). Números completos em `relatorios/resumo_validacao.csv`, gerado automaticamente pelo script.

A coordenada repetida entre acidentes distintos, portanto, não parece ser majoritariamente erro de geocodificação. É compatível com pontos reais de concentração de acidentes, que é justamente o padrão que o subtema busca identificar. O teste não prova isso de forma definitiva (ver limitações abaixo), mas é a evidência disponível até aqui.

**Limitações:** as bounding boxes por UF usadas nas checagens de faixa são retângulos aproximados, não polígonos reais dos estados. Correlação alta indica consistência entre KM e coordenada, não confirma correção geográfica absoluta, pois um deslocamento sistemático constante preservaria a correlação. A separação alta/baixa confiança usa só repetição exata de coordenada como critério, é uma heurística.

### 2.3 Entidades preliminares

```
ACIDENTE (1) ──< PESSOA (N)
    └──────────< VEICULO (N)
```

- **Acidente** — 1 por `(ano, id)`: data, hora, localização, causa, tipo, gravidade, condições, coordenada.
- **Pessoa** — 1 por `pesid`, FK para Acidente: tipo de envolvido, estado físico, idade, sexo.
- **Veículo** — 1 por `id_veiculo`, FK para Acidente: tipo, marca, ano de fabricação.

---

## 3. Recorte Nordeste

144.990 acidentes nos 9 estados do Nordeste (BA, PE, CE, MA, PB, PI, RN, AL, SE), com coordenada válida e coerente com a UF declarada na quase totalidade dos casos. Detalhamento por estado em `relatorios/resumo_nordeste.csv`.

---

## 4. Definição de subtema

### Três subtemas considerados

1. **Rodovias mais perigosas do Nordeste** — trechos críticos com maior incidência de acidentes na região.
2. **Acidentes causados por relações ambientais** — correlação entre condições climáticas, relevo e ocorrências nas rodovias.
3. **Faixas etárias mais propensas a acidentes** — perfil etário dos envolvidos em sinistros de trânsito.

### Subtema escolhido: Rodovias mais perigosas do Nordeste

O recorte tem volume que sustenta a análise, e a coordenada foi validada antes de ser usada, não assumida. Diferente de uma escolha baseada só na existência da coluna lat/long, o caminho até aqui envolveu encontrar e corrigir dois problemas reais (parsing decimal e metodologia do teste de plausibilidade) e chegar a uma consistência estatística forte.

### Perguntas que o banco deverá responder
1. Existem clusters geográficos que concentram acidentes de múltiplos tipos e causas, sugerindo problema de infraestrutura em vez de comportamento pontual do condutor?
2. Os trechos com maior concentração de acidentes coincidem com os de maior letalidade, ou existem "pontos cegos", com poucos acidentes e alta gravidade?
3. Coordenadas repetidas entre acidentes concentram tipos ou causas específicas, diferentes do padrão geral da rodovia?
4. Rodovias com maior extensão numa UF apresentam maior densidade de acidentes noturnos, e isso muda com o traçado da via?


---

## 5. Fluxo do trabalho executado

1. Identificação da fonte oficial e mapeamento das variantes de dataset
2. Download dos 10 anos (2017 a 2026)
3. Construção do pipeline de ETL (`analisar_acidentes_prf.py`)
4. Identificação e correção do bug de parsing decimal
5. Primeira tentativa de validação geodésica, com resultado fraco, investigado
6. Identificação e correção da falha metodológica no teste
7. Validação do teste corrigido contra dado sintético de trajetória conhecida
8. Aplicação do teste corrigido aos dados reais, com consistência forte confirmada
9. Recorte e validação específica do Nordeste
10. Identificação preliminar de entidades (Acidente, Pessoa, Veículo)
11. Definição do subtema e formulação das perguntas de pesquisa
12. Criação/Modelagem do DER
13. Criação do Dicionário de Dados
14. Analise de propostas
15. Criação de um novo DER
16. Criação de um novo Dicionário de Dados
17. Normalização e adição de colunas
18. Script de população
---

## 6. O QUE MUDOU DO ENTREGÁVEL 1 PARA O ENTREGÁVEL 2

### Escopo Amplo da Tabela Original

Na tabela de dados originais vindas dos dados públicos da PRF, os dados tinham uma certa redundância (colunas desnecessárias), a seguir, o que foi removido/alterado:
1. **4 colunas: ilesos, feridos_leves, feridos_graves, mortos (REMOVIDO)** (Essas colunas foram descartadas por ser binárias, podendo está em uma única colunas através de um ENUM, porém não utilizamos, preferimos utilizar outra coluna chamada **estado_fisico**)
2. **Coluna dia da semana: (REMOVIDO)** Como a data da ocorrência já está armazenada, não faz sentido ocupar espaço armazenando o dia da semana, já que podemos calcular em qual dia ocorreu através da data.
3. **uso_solo: (ALTERADO)** o uso do solo na tabela de dados originais, estava armazenada em texto, foi definido renomear para **uso_solo_urbano** para conseguir utilizar valor BOOLEAN.
## Diferenças

No entregável 1, os dados estavam desorganizados, fizemos apenas uma tabela staging para tratar valores que estavam com divergências em relação ao dicionário.
No entregável 2, fizemos o DER para organizar os dados, o dicionário de dados explicando o DER.

- O DER foi feito para responder as perguntas principais do subtema escolhido **Rodovias Mais Perigosas do Nordeste**, por isso há algumas restrições de entrada de dados nas tabelas que iremos montar, por exemplo, só podem entrar acidentes nos quais a UF (Unidade Federativa) pertençam ao Nordeste.

Com esse modelo relacional, será possível obter insights de quais rodovias são mais perigosas, quais as relações entre estado da via e o acidente, quais locais têm maior concentração de acidentes que deixam vitimas fatais etc.

--- 

## 7. Divisão de responsabilidades

> Cada integrante preenche a própria linha e faz commit da atualização.

| Nome | Etapa sob responsabilidade |
|---|---|
| João Everthon |  1. Validação de coordenadas (Haversine e Spearman)<br>2. Redação e manutenção do README<br>3. Dashboard no Metabase (consultas SQL, mapas e exportações)|
| Kauã Henrique | 1. Download da base de dados em csv <br> 2. parse para tabela de STAGING <br> 3. criação do segundo DER (Uso de IA) <br> 4. criação do dicionário de dados do DER|
| Maria Alícia |1. Auxílio na definição dos subtemas, perguntas e slide 2. Elaboração do roteiro de apresentação do segundo vídeo |
| Érico Pires | 1.Confeccionar Slides para a apresentação em sala <br> 2. Criação do DER - versão 1 |
| Julio Cezar | 1. Confeccionar Slides, Compilação e edição do Video da apresentação e Apresentação <br>2.Confeccionar Slides e apresentação |

---

## 8. Relatório resumido de reuniões

> Cada integrante confirma presença e registra as decisões da reunião em que participou.

| Data | Participantes | Pauta / decisões |
|---|---|---|
| 08/09/2026 | João Everthon, Kauã Henrique, Maria Alícia, Érico Pires, Julio Cezar | Reunião via Meet. Definição dos subtemas e divisão de tarefas. |
| 13/09/2026 | Júlio e Érico| Reunião via Meet. Montagem do slide de apresentação (fluxo desta fase). |

---

## 9. Modelo de Dados

Aqui está apresentado o modelo de dados proposto.

A seguir, o DER

![DER](organizacao_dos_dados/V2/DER_PRF_V2.png)

A seguir, o schema criado (arquivo .sql) e o DataBase Populado

[Schema](tabela_do_modelo/schema.sql) <br> [Populado](tabela_do_modelo/tabela_populada.dump)
---

## 10. Uso de IA

Duas conversas com o Claude (Anthropic) apoiaram esta fase:

1. Exploração dos dados, construção e depuração do pipeline de validação geoespacial.        
   > Link público da conversa: [Conversa Claude - Validação Geoespacial](https://claude.ai/share/ca4153a4-4e2a-45fa-90dd-f27a3e386501)
2. Criação e investigação do algoritmo de parse dos dados para estruturação em SQL (tabelas de staging, bug de conversão de datas).
   > Link público da conversa: [Canversa - Claude - script de STAGING](https://claude.ai/share/6b45e0e5-2052-41a9-b1ce-55b9b351e106)
3. DER e Dicionário de Dados.
    > links público da conversa: <br>
   [DER e Dicionário de Dados - Gemini](https://share.gemini.google/bUpySgiQHjOS) <br> [DER e Dicionário de Dados - Claude](https://claude.ai/share/7999ead1-6a44-4e9e-b0f3-684135b69472) 
4. Criação de Scripts de normalização geo e população de DataBase.
    > links públicos da conversa:
    [Normalização and população](https://claude.ai/share/8a1c500d-1361-4fe8-a865-4a7c268614d7)
---

---

## 11. Apresentação

Pitch de 10 minutos da Fase 01.

| Material | Link |
|---|---|
| Slide em PDF — Fase 01 | [Slides do projeto FBD — 1ª etapa](<Slides do projeto FBD - 1ª etapa.pdf>) |
| Slides em PDF — Fase 02 | [SLIDES Fase 2.pdf](<SLIDES Fase 2.pdf>) |
| Vídeo da apresentação Fase 1 | [YouTube ](https://youtu.be/hHYtvnSEuAs) |
| Vídeo da apresentação Fase 2 | [YouTube ](https://youtu.be/Nu18L4W3T5Q) |
| Vídeo da apresentação Fase Final | [YouTube ](https://youtu.be/OIgXYr21i8A) |
| Slides em PDF — Fase Final | [Pitch_FBD_Rodovias_mais_perigosas_do_Nordeste.pdf](https://github.com/user-attachments/files/36064748/Pitch_FBD_Rodovias_mais_perigosas_do_Nordeste.pdf) |

