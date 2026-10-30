# O QUE MUDOU DO ENTREGÁVEL 1 PARA O ENTREGÁVEL 2

## Escopo Amplo da Tabela Original

Na tabela de dados originais vindas dos dados públicos da PRF, os dados tinham uma certa redundância (colunas desnecessárias), a seguir, o que foi removido/alterado:
1. **4 colunas: ilesos, feridos_leves, feridos_graves, mortos (REMOVIDO)** (Essas colunas foram descartadas por ser binárias, podendo está em uma única colunas através de um ENUM, porém não utilizamos, preferimos utilizar outra coluna chamada **estado_fisico**)
2. **Coluna dia da semana: (REMOVIDO)** Como a data da ocorrência já está armazenada, não faz sentido ocupar espaço armazenando o dia da semana, já que podemos calcular em qual dia ocorreu através da data.
3. **uso_solo: (ALTERADO)** o uso do solo na tabela de dados originais, estava armazenada em texto, foi definido renomear para **uso_solo_urbano** para conseguir utilizar valor BOOLEAN.
## Diferenças

No entregável 1, os dados estavam desorganizados, fizemos apenas uma tabela staging para tratar valores que estavam com divergências em relação ao dicionário.
No entregável 2, fizemos o DER para organizar os dados, o dicionário de dados explicando o DER.

- O DER foi feito para responder as perguntas principais do subtema escolhido **Rodovias Mais Perigosas do Nordeste**, por isso há algumas restrições de entrada de dados nas tabelas que iremos montar, por exemplo, só podem entrar acidentes nos quais a UF (Unidade Federativa) pertençam ao Nordeste.

Com esse modelo relacional, será possível obter insights de quais rodovias são mais perigosas, quais as relações entre estado da via e o acidente, quais locais têm maior concentração de acidentes que deixam vitimas fatais etc.

## Divisão de Responsabilidades no Entregável 2

1. Érico Pires: Criação do primeiro DER (protótipo)
2. Kauã Teles: Criação do segundo DER (atual) e Dicionário de Dados
3. Maria Alice: Criação do roteiro de apresentação
4. Júlio César: Criação dos Slides de Apresentação e Edição do vídeo
5. João Everthon: ideação dos protótipos DER
