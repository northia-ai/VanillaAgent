================================================================================
  VanillaAgent — Receita de Agente LangGraph
================================================================================

O VanillaAgent é um agente didático e genérico construído sobre LangGraph.
Seu objetivo é servir como ponto de partida (template) para novos agentes,
demonstrando os padrões de estrutura, fluxo e integração com LLM.


--------------------------------------------------------------------------------
  ESTRUTURA DE DIRETÓRIOS
--------------------------------------------------------------------------------

VanillaAgent/
├── agents/
│   └── vanilla_agent/
│       ├── graph/
│       │   ├── builder.py              # Monta e compila o StateGraph
│       │   └── nodes/
│       │       ├── context_node.py     # Nó de pré-processamento (sem LLM)
│       │       └── vanilla_agent_node.py  # Nó principal do agente (LLM)
│       ├── prompts/
│       │   └── vanilla_agent_prompt.py # Prompt XML em 5 seções
│       ├── schemas/
│       │   └── vanilla_agent_schemas.py  # State e AgentOutput (Pydantic)
│       └── tools/
│           └── vanilla_agent_tool.py   # Ferramentas disponíveis ao agente
├── common/
│   └── settings.py       # Configurações via .env (pydantic-settings)
├── .env                  # Credenciais (nunca commitar)
├── requirements.txt      # Dependências Python
└── run_vanilla_agent.py  # Script de execução e teste


--------------------------------------------------------------------------------
  FLUXO DE EXECUÇÃO
--------------------------------------------------------------------------------

  START
    │
    ▼
  context_node          ← nó de pré-processamento (sem LLM)
    │                     define user_name no State com base em lógica local
    ▼
  agent (ReAct step)    ← LLM com bind_tools()
    │                     recebe o prompt com {user_name} preenchido
    │                     decide se precisa chamar uma tool
    ├─── tool_calls? ──► vanilla_agent_tools  ← ToolNode executa a tool
    │                          │
    │         ◄────────────────┘  ToolMessage adicionada ao State
    │
    ▼
  agent (Format step)   ← LLM com with_structured_output(AgentOutput)
    │                     acionado quando a última mensagem é ToolMessage
    │                     produz o AgentOutput estruturado final
    ▼
  END


--------------------------------------------------------------------------------
  COMPONENTES
--------------------------------------------------------------------------------

context_node.py
  Nó assíncrono simples, sem LLM. Executa lógica de pré-processamento e
  atualiza o State antes do agente rodar. Útil para carregar configurações,
  resolver contexto do usuário, consultar banco de dados, etc.

vanilla_agent_node.py
  Contém dois elementos centrais:

  get_agent_runnable(cfg)
    Cria o LLM com with_structured_output(AgentOutput). Usado exclusivamente
    no Format step para produzir a resposta final estruturada.

  make_agent_node(agent_runnable, cfg)
    Factory que retorna o nó assíncrono do agente. O nó opera em dois modos:

    • ReAct step  — last message NÃO é ToolMessage
                    usa LLM com bind_tools(TOOLS)
                    decide se chama uma tool ou responde diretamente

    • Format step — last message É ToolMessage
                    usa agent_runnable (with_structured_output)
                    produz o AgentOutput final

vanilla_agent_prompt.py
  Prompt estruturado em XML com 5 seções privadas (_prmpt_*) concatenadas:
    1. <role> + <objectives>    — papel e objetivos do agente
    2. <context>                — conceitos e conhecimento de domínio
    3. <output_schema>          — esquema Pydantic esperado na saída
    4. <operating_guidelines>   — tarefas e entradas
    5. <constraints>            — restrições de comportamento

  Suporta placeholders via .partial() no nó. Ex: {user_name}.

vanilla_agent_schemas.py
  State(MessagesState)    — estado do grafo; adicione campos de domínio aqui
  AgentOutput(BaseModel)  — esquema do structured output do LLM

vanilla_agent_tool.py
  Ferramentas decoradas com @tool. Cada tool deve ter docstring completa
  (Args / Returns / Notes / Raises) pois o LangChain usa para gerar o
  schema enviado ao LLM.

builder.py
  Monta o StateGraph, registra os nós e edges, compila com MemorySaver
  (checkpointing em memória). Exporta graph.mmd (Mermaid) ao compilar.

  route_after_agent(state) → "tools" | "end"
    Função de roteamento: verifica se a última AIMessage contém tool_calls.


--------------------------------------------------------------------------------
  SCHEMAS
--------------------------------------------------------------------------------

State (graph state):
  messages   : list[BaseMessage]   ← gerenciado pelo add_messages reducer
  query      : str                 ← input opcional do usuário
  user_name  : str                 ← definido pelo context_node

AgentOutput (structured output):
  name        : str   ← nome do usuário
  profession  : str   ← profissão retornada pela tool
  ai_response : str   ← resposta em linguagem natural ao usuário


--------------------------------------------------------------------------------
  CONFIGURAÇÃO (.env)
--------------------------------------------------------------------------------

  OPENAI_API_KEY      obrigatório
  LANGSMITH_API_KEY   para tracing no LangSmith (opcional)

  Variáveis setadas pelo script de execução:
  LANGCHAIN_TRACING_V2=true
  LANGCHAIN_PROJECT=VanillaAgent


--------------------------------------------------------------------------------
  COMO EXECUTAR
--------------------------------------------------------------------------------

  # Ativar o venv local
  .\.venv\Scripts\Activate.ps1

  # Rodar o agente
  python run_vanilla_agent.py


--------------------------------------------------------------------------------
  COMO ADAPTAR PARA UM NOVO AGENTE
--------------------------------------------------------------------------------

  1. Copie agents/vanilla_agent/ para agents/<nome_do_agente>/
  2. Renomeie os arquivos seguindo o padrão <nome>_schemas.py, etc.
  3. State          — adicione campos de domínio relevantes
  4. AgentOutput    — defina os campos do structured output
  5. Prompt         — preencha as 5 seções XML com o contexto do agente
  6. Tool(s)        — implemente as ferramentas necessárias
  7. context_node   — adapte ou remova o pré-processamento
  8. builder.py     — ajuste nós, edges e roteamento se necessário
  9. settings.py    — adicione novas variáveis de ambiente em Settings

================================================================================
