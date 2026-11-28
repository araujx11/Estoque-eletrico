# Manual do Usuário — ElectroStock

Versão do sistema: **1.0.0** · Sprint 12 · Grupo 9 (Fábrica de Software)

Este manual explica como usar o ElectroStock no dia a dia. Não é preciso conhecer programação: basta um navegador
(Chrome, Edge ou Firefox) e o endereço do sistema que a equipe de TI informar (na instalação local, `http://127.0.0.1:8000/`).
As imagens foram tiradas do sistema em execução, com os dados fictícios de demonstração.

## 1. Apresentação e objetivo

O ElectroStock controla o estoque de materiais elétricos de uma empresa de engenharia com **várias obras ao mesmo tempo**
(Recife, Jaboatão, Olinda…). Ele resolve três problemas:

- **Dois pedidos não podem levar o mesmo material.** Quando várias obras pedem o mesmo cabo ao mesmo tempo, o sistema
  entrega só o que existe; o estoque nunca fica negativo.
- **Quem precisa mais recebe primeiro.** Os pedidos são atendidos por prioridade: obra parada por falta de material,
  nível de prioridade da obra, prazo mais próximo e, por fim, ordem de chegada.
- **Tudo fica registrado.** Entradas, saídas, ajustes e devoluções formam um histórico que pode ser filtrado e exportado
  para o Excel.

## 2. Público-alvo e perfis

Cada pessoa entra com o próprio e-mail e senha. O que ela vê no menu depende do **perfil**:

| Perfil | Quem é | O que pode fazer |
|---|---|---|
| **Gestor** | coordenação / administração | tudo: usuários, obras, materiais, movimentações, pedidos, relatórios, diagnóstico e auditoria |
| **Almoxarife** | responsável pelo almoxarifado | materiais e categorias, entradas, ajustes, devoluções, diagnóstico e relatórios; consulta obras e pedidos |
| **Engenheiro** | responsável por uma obra | faz e acompanha pedidos **da própria obra**; vê dashboard, materiais, busca e relatórios só da sua obra |

Se uma opção não aparece no seu menu, o seu perfil não tem acesso a ela. Fale com um gestor.

## 3. Acesso e autenticação

### 3.1 Entrar no sistema

1. Abra o endereço do sistema no navegador.
2. Digite o **e-mail** e a **senha** cadastrados pelo gestor.
3. Clique em **Entrar**. O sistema abre o **Dashboard**.

![Tela de login](img/manual/01_login.png)

### 3.2 Problemas comuns no login

| O que aparece | O que significa | O que fazer |
|---|---|---|
| «E-mail ou senha incorretos» | e-mail ou senha não conferem | confira o e-mail e digite a senha de novo (atenção ao Caps Lock) |
| «Muitas tentativas. Tente novamente em N minutos.» | foram **5 erros seguidos** com esse e-mail | espere o tempo indicado (15 minutos por padrão) ou peça a um gestor para redefinir a senha |
| «Usuário desativado. Procure um gestor.» | o acesso foi desativado | fale com um gestor |
| «Sessão inválida ou expirada. Faça login novamente.» | a sessão dura **8 horas** e terminou | entre de novo; o sistema volta à tela de login sozinho |

![Mensagem de senha incorreta](img/manual/02_login_erro.png)

### 3.3 Sair

Clique em **Sair**, no canto inferior esquerdo, abaixo do seu nome e perfil. Em computadores compartilhados, sempre saia ao terminar.

### 3.4 Esqueci minha senha

Não há recuperação por e-mail. Peça a um **gestor**: na tela **Usuários**, ele usa **Redefinir senha** e informa a nova senha a você.
Senhas precisam ter **pelo menos 8 caracteres**.

## 4. Conhecendo a tela

Todas as telas seguem o mesmo padrão:

- **Menu lateral (esquerda):** as telas que o seu perfil pode usar. A tela aberta fica destacada em azul.
- **Rodapé do menu:** seu nome, seu perfil e o botão **Sair**.
- **Área central:** formulários (cartões com título, como «Novo material») e tabelas com filtros.
- **Avisos:** mensagens curtas aparecem no canto inferior direito e somem sozinhas. Verde = deu certo; vermelho = algo impediu a operação.
- **Celular:** em telas estreitas o menu fica recolhido em um botão no topo, e as tabelas rolam para o lado.

## 5. Telas e funcionalidades

### 5.1 Dashboard

Primeira tela após o login. Mostra:

- **indicadores** (total de materiais, materiais em alerta, requisições abertas, taxa de atendimento, devoluções e materiais em déficit). Clicar em um indicador abre a tela correspondente;
- **gráficos** de pedidos por dia, por status, materiais mais pedidos e consumo por obra;
- **atividade recente** do estoque e **alertas** de materiais no nível crítico;
- **seletor de período** (7 dias, 30 dias ou tudo).

O engenheiro vê os números só da própria obra.

![Dashboard do gestor](img/manual/03_dashboard.png)

### 5.2 Busca

Digite pelo menos **2 letras** e clique em **Pesquisar** (ou Enter). O sistema procura em materiais, obras, pedidos, movimentações e
usuários, mostrando só o que o seu perfil pode ver. O botão **Abrir** leva à tela do item.

![Busca global](img/manual/14_busca.png)

### 5.3 Materiais

Cadastro e consulta dos materiais. Cada linha mostra o estoque atual, o **nível crítico** (quantidade mínima desejada) e uma barra de nível.

- **Filtros:** categoria, **Só críticos**, **Mostrar desativados** (gestor) e busca por nome.
- **Editar:** carrega o material no formulário para mudar nome, categoria, unidade e nível crítico. O **estoque não muda pela edição** (o campo fica bloqueado): use **Movimentações**. A **unidade** não pode ser trocada depois que o material tem histórico.
- **+ Entrada:** atalho para registrar uma entrada desse material.
- **Desativar / Reativar** (gestor): o material sai das listas, mas o histórico é mantido. Nada é apagado.
- **Categorias:** cartão à direita para criar, renomear e remover categorias (só é possível remover categoria sem materiais).

![Tela de materiais](img/manual/04_materiais.png)

### 5.4 Movimentações

Três formulários e o histórico (gestor e almoxarife):

| Formulário | Quando usar | Efeito no estoque |
|---|---|---|
| **Registrar entrada** | chegada de compra ou recebimento | soma |
| **Registrar ajuste de inventário** | a contagem física difere do sistema (motivo obrigatório) | soma (+) ou subtrai (−) |
| **Registrar devolução** | a obra devolveu material que sobrou (motivo obrigatório) | soma; só até o que a obra recebeu |

O **histórico** mostra data, material, tipo, quantidade, saldo após a operação, responsável e observação. Use os filtros
(material, tipo, período, texto) e **Exportar CSV** para abrir no Excel.

![Formulários de movimentação](img/manual/09_movimentacoes_form.png)

### 5.5 Obras

Cadastro das obras (gestor): nome, cidade, cliente, responsável, data de início, prazo, **nível de prioridade** (1 = mais urgente, 5 = menos)
e a marcação **parada por falta de material**, que coloca os pedidos da obra na frente da fila.
Botões por obra: **Requisições** (pedidos da obra), **Andamento** (progresso e finalização) e **Desativar / Reativar**.
Obra finalizada ou desativada não recebe novos pedidos.

![Tela de obras](img/manual/06_obras.png)

### 5.6 Requisições (pedidos)

Onde o engenheiro (ou o gestor) pede material e onde todos acompanham os pedidos.
A lista **atualiza sozinha a cada 3 segundos**. Os status possíveis são:

| Status | Significado |
|---|---|
| **Pendente** | na fila, aguardando um processador |
| **Em processamento** | sendo analisado agora |
| **Aprovada** | entregue por completo |
| **Parcial** | só parte foi entregue (o estoque não era suficiente) |
| **Negada** | nada foi entregue (estoque zerado para esse material) |
| **Erro** | falha técnica; o sistema tenta de novo sozinho |

O botão **Devolver** em um pedido atendido abre a devolução já preenchida com a obra e o material.

![Pedidos processados](img/manual/19_requisicoes_processadas.png)

### 5.7 Diagnóstico de déficit

(Gestor e almoxarife.) Antes de os pedidos serem processados, mostra **como o estoque atual seria dividido** entre os pedidos abertos,
seguindo a mesma prioridade da fila. Cada material recebe um semáforo:

| Semáforo | Significado |
|---|---|
| 🟢 Verde | atende todos os pedidos e sobra acima do nível crítico |
| 🟡 Amarelo | atende todos, mas o estoque fica no nível crítico ou abaixo |
| 🔴 Vermelho | não atende todos: mostra o **déficit** e quais obras ficarão parciais ou sem material |

A área **«E se…?»** simula um pedido hipotético (obra + material + quantidade) sem gravar nada.

![Diagnóstico de déficit](img/manual/12_diagnostico.png)

### 5.8 Relatórios

Seis relatórios em abas, todos com filtros e **Exportar CSV** (abre direto no Excel, com vírgula decimal):

1. **Consumo por obra e material** — quanto cada obra consumiu, já descontadas as devoluções;
2. **Requisições por período** — pedidos por dia ou por semana e por status;
3. **Estoque crítico** — materiais no nível mínimo ou abaixo;
4. **Taxa de atendimento** — aprovados, parciais, negados e déficit acumulado;
5. **Movimentações por material** — entradas, saídas, devoluções e ajustes (gestor e almoxarife);
6. **Desempenho do processamento** — tempo de espera na fila (gestor e almoxarife).

![Relatórios](img/manual/13_relatorios.png)

### 5.9 Usuários

(Gestor.) Cadastra pessoas com nome, e-mail, perfil e senha inicial. O **engenheiro precisa estar vinculado a uma obra**.
Na lista: **Editar** (nome, perfil, obra e a caixa **Usuário ativo**, que desativa ou reativa o acesso) e **Redefinir senha**.
Um gestor não consegue remover o próprio acesso de gestor.

![Usuários](img/manual/15_usuarios.png)

### 5.10 Auditoria

(Gestor.) Registro de **quem fez o quê e quando**: cadastros, edições, desativações, logins bloqueados, pedidos em erro.
Filtre por ação, usuário e período, veja o histórico de um registro e exporte em CSV. Senhas nunca são gravadas.

![Auditoria](img/manual/16_auditoria.png)

## 6. Passo a passo dos principais fluxos

### 6.1 Cadastrar um material (gestor ou almoxarife)

1. Menu **Materiais**.
2. No cartão **Novo material**, preencha **Nome**, **Quantidade em estoque** (saldo inicial), **Unidade** e **Estoque crítico**.
3. Escolha a **Categoria** (opcional).
4. Clique em **Salvar**. O material aparece na tabela **Estoque**.

Unidades contáveis (`un`, `cx`, `rolo`, `barra`, `pç`, `par`) **só aceitam números inteiros**. Se digitar 2,5 unidades, o próprio
formulário avisa antes de enviar:

![Validação de unidade inteira](img/manual/05_material_erro.png)

### 6.2 Registrar a chegada de material (entrada)

1. Menu **Movimentações** (ou o botão **+ Entrada** na lista de materiais).
2. Em **Registrar entrada**, escolha o **Material** (o saldo atual aparece entre parênteses).
3. Informe a **Quantidade** e, se quiser, a **Observação** (ex.: número da nota fiscal).
4. Clique em **Registrar entrada**. O aviso mostra o novo saldo, e a linha aparece no topo do histórico.

![Entrada registrada](img/manual/10_movimentacao_ok.png)

### 6.3 Fazer um pedido de material (engenheiro ou gestor)

1. Menu **Requisições**.
2. Em **Nova requisição**, escolha a **Obra** (o engenheiro já vem com a sua).
3. Escolha o **Material** e a **Quantidade**. Abaixo do campo aparece o **disponível** no momento.
4. Para pedir mais de um material no mesmo pedido, clique em **+ Adicionar material** (o **×** remove uma linha).
5. Clique em **Enviar pedido para a fila**.

![Pedido com dois materiais](img/manual/07_requisicao_form.png)

6. O pedido aparece como **Pendente** e, em segundos, muda para **Aprovada**, **Parcial** ou **Negada**. Não é preciso recarregar a página.

![Pedido enviado](img/manual/08_requisicoes.png)

> O «disponível» mostrado no formulário é o saldo **naquele momento**. Se outra obra com prioridade maior pedir o mesmo material
> ao mesmo tempo, ela é atendida primeiro e o seu pedido pode ficar **Parcial**. Isso é esperado: é o sistema protegendo o estoque.

O engenheiro vê apenas os pedidos da própria obra:

![Pedidos na visão do engenheiro](img/manual/18_engenheiro_requisicoes.png)

### 6.4 Devolver material que sobrou

1. Em **Requisições**, clique em **Devolver** no pedido atendido (ou vá em **Movimentações › Registrar devolução**).
2. Confira o material e a **Obra de origem**, informe a **Quantidade** e o **Motivo**.
3. Clique em **Registrar devolução**. O saldo do material aumenta e o consumo da obra diminui nos relatórios.

Se a quantidade for maior do que a obra recebeu, aparece «Devolução acima do limite: só é possível devolver N…».

### 6.5 Conferir se vai faltar material (diagnóstico)

1. Menu **Diagnóstico de déficit**.
2. Veja os materiais em 🔴 e 🟡 (marque **Só materiais com atenção** para filtrar).
3. Abra um material para ver, obra por obra, quanto cada pedido receberia.
4. Use **«E se…?»** para testar um pedido antes de fazê-lo.
5. Com o déficit em mãos, registre uma **entrada** (compra) ou ajuste a **prioridade** da obra.

### 6.6 Gerar um relatório para o Excel

1. Menu **Relatórios** e escolha a aba.
2. Ajuste os filtros (período, obra, material).
3. Clique em **Exportar CSV**. O arquivo baixado abre direto no Excel.

### 6.7 Cadastrar um novo usuário (gestor)

1. Menu **Usuários** › formulário de cadastro.
2. Preencha nome, e-mail, perfil e uma senha inicial (8 caracteres ou mais).
3. Se o perfil for **Engenheiro**, escolha a obra.
4. Clique em **Salvar** e passe o e-mail e a senha inicial para a pessoa.

### 6.8 Cadastrar uma obra e finalizá-la (gestor)

1. Menu **Obras** › preencha nome, cidade, cliente, responsável, início, prazo e prioridade › **Salvar**.
2. Durante a obra, use **Andamento** para atualizar o percentual.
3. Ao terminar, abra **Andamento** e marque **Marcar obra como finalizada**: a obra deixa de aceitar pedidos, mas o histórico continua nos relatórios.

## 7. Mensagens, validações e situações comuns

As mensagens do sistema são em português e dizem o que corrigir. As mais frequentes:

| Mensagem | Por que aparece | O que fazer |
|---|---|---|
| «Seu perfil não tem permissão para esta operação» | a ação é de outro perfil | peça a um gestor |
| «Você só pode operar na sua própria obra» | engenheiro tentando pedir para outra obra | escolha a sua obra |
| «Já existe um material com esse nome» | nomes de material são únicos (maiúsculas não contam) | use o material existente ou mude o nome |
| «…ele está desativado. Reative-o em vez de criar outro.» | o material existe, mas foi desativado | gestor: **Mostrar desativados › Reativar** |
| «A unidade não pode ser trocada: este material já tem N registro(s)…» | a unidade é fixa depois que há histórico | cadastre um material novo, se a unidade estiver errada |
| «O estoque não é alterado pela edição do material…» | tentativa de mudar o saldo pela edição (por outro programa ou versão antiga da tela) | registre uma entrada ou um ajuste em **Movimentações** |
| «Obra finalizada não aceita novas requisições» | a obra foi encerrada | escolha outra obra ou fale com o gestor |
| «Material desativado não aceita novos pedidos» | o material foi retirado de uso | escolha outro material |
| «Devolução acima do limite…» | devolvendo mais do que a obra recebeu | corrija a quantidade ou a obra de origem |
| «Há N requisição(ões) pendente(s)/em processamento…» | tentando desativar algo com pedidos em andamento | espere o processamento terminar |
| «Há N material(is) nesta categoria…» | removendo categoria em uso | mude a categoria dos materiais antes |
| «Engenheiro precisa estar vinculado a uma obra» | cadastro de engenheiro sem obra | escolha a obra no cadastro |
| Campo destacado com «deve ser maior que 0» | quantidade zero ou negativa | informe um valor positivo |

Outras situações:

- **O pedido ficou «Parcial» ou «Negada».** Não havia estoque suficiente quando ele foi processado. Veja o Diagnóstico e registre uma entrada; depois faça um novo pedido do que faltou.
- **O pedido ficou «Pendente» por muito tempo.** O processamento pode estar desligado no servidor. Avise o responsável técnico (ver Manual Técnico, `N_WORKERS`).
- **A tela voltou para o login sozinha.** A sessão expirou (8 horas). Entre de novo.
- **O CSV abriu tudo em uma coluna.** O arquivo usa ponto e vírgula e vírgula decimal (padrão do Excel em português). Em outro programa, escolha «;» como separador.
- **Não encontro um material ou obra.** Ele pode estar desativado: o gestor marca **Mostrar desativados** para vê-lo.
