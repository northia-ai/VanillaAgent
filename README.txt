================================================================================
  VanillaAgent — LangGraph Agent Template
================================================================================

VanillaAgent is a generic reference agent built on LangGraph.
It serves as a starting point (template) for new agents, demonstrating
patterns for structure, graph flow, and LLM integration.


--------------------------------------------------------------------------------
  DIRECTORY STRUCTURE
--------------------------------------------------------------------------------

VanillaAgent/
├── agents/
│   └── vanilla_agent/
│       ├── graph/
│       │   ├── builder.py              # Builds and compiles the StateGraph
│       │   └── nodes/
│       │       ├── context_node.py     # Pre-processing node (no LLM)
│       │       └── vanilla_agent_node.py  # Main agent node (LLM)
│       ├── prompts/
│       │   └── vanilla_agent_prompt.py # XML prompt in 5 sections
│       ├── schemas/
│       │   └── vanilla_agent_schemas.py  # State and AgentOutput (Pydantic)
│       └── tools/
│           └── vanilla_agent_tool.py   # Tools available to the agent
├── common/
│   └── settings.py       # Configuration via .env (pydantic-settings)
├── .env                  # Credentials (never commit)
├── requirements.txt      # Python dependencies
└── run_vanilla_agent.py  # Execution and test script


--------------------------------------------------------------------------------
  EXECUTION FLOW
--------------------------------------------------------------------------------

  START
    │
    ▼
  context_node          ← pre-processing node (no LLM)
    │                     sets user_name in State using local logic
    ▼
  agent (ReAct step)    ← LLM with bind_tools()
    │                     receives prompt with {user_name} filled in
    │                     decides whether a tool call is needed
    ├─── tool_calls? ──► vanilla_agent_tools  ← ToolNode executes the tool
    │                          │
    │         ◄────────────────┘  ToolMessage added to State
    │
    ▼
  agent (Format step)   ← LLM with with_structured_output(AgentOutput)
    │                     triggered when the last message is a ToolMessage
    │                     produces the final structured AgentOutput
    ▼
  END


--------------------------------------------------------------------------------
  COMPONENTS
--------------------------------------------------------------------------------

context_node.py
  Simple async node, no LLM. Runs pre-processing logic and updates the State
  before the agent executes. Useful for loading config, resolving user context,
  querying a database, etc.

vanilla_agent_node.py
  Contains two core elements:

  get_agent_runnable(cfg)
    Creates the LLM with with_structured_output(AgentOutput). Used exclusively
    in the Format step to produce the final structured response.

  make_agent_node(agent_runnable, cfg)
    Factory that returns the async agent node. The node operates in two modes:

    • ReAct step  — last message is NOT a ToolMessage
                    uses LLM with bind_tools(TOOLS)
                    decides whether to call a tool or respond directly

    • Format step — last message IS a ToolMessage
                    uses agent_runnable (with_structured_output)
                    produces the final AgentOutput

vanilla_agent_prompt.py
  XML-structured prompt with 5 private sections (_prmpt_*) concatenated:
    1. <role> + <objectives>    — agent role and objectives
    2. <context>                — domain knowledge and concepts
    3. <output_schema>          — expected Pydantic output schema
    4. <operating_guidelines>   — tasks and inputs
    5. <constraints>            — behavioral constraints

  Supports placeholders via .partial() in the node. E.g.: {user_name}.

vanilla_agent_schemas.py
  State(MessagesState)    — graph state; add domain fields here
  AgentOutput(BaseModel)  — LLM structured output schema

vanilla_agent_tool.py
  Tools decorated with @tool. Each tool must have a complete docstring
  (Args / Returns / Notes / Raises) as LangChain uses it to generate
  the schema sent to the LLM.

builder.py
  Builds the StateGraph, registers nodes and edges, compiles with MemorySaver
  (in-memory checkpointing). Exports graph.mmd (Mermaid) on compile.

  route_after_agent(state) → "tools" | "end"
    Routing function: checks whether the last AIMessage contains tool_calls.


--------------------------------------------------------------------------------
  SCHEMAS
--------------------------------------------------------------------------------

State (graph state):
  messages   : list[BaseMessage]   ← managed by the add_messages reducer
  query      : str                 ← optional user input
  user_name  : str                 ← set by context_node

AgentOutput (structured output):
  name        : str   ← user's name
  profession  : str   ← profession returned by the tool
  ai_response : str   ← natural language response to the user


--------------------------------------------------------------------------------
  CONFIGURATION (.env)
--------------------------------------------------------------------------------

  OPENAI_API_KEY      required
  LANGSMITH_API_KEY   for LangSmith tracing (optional)

  Variables set by the run script:
  LANGCHAIN_TRACING_V2=true
  LANGCHAIN_PROJECT=VanillaAgent


--------------------------------------------------------------------------------
  HOW TO RUN
--------------------------------------------------------------------------------

  # Activate the local venv
  .\.venv\Scripts\Activate.ps1

  # Run the agent
  python run_vanilla_agent.py


--------------------------------------------------------------------------------
  HOW TO ADAPT FOR A NEW AGENT
--------------------------------------------------------------------------------

  1. Copy agents/vanilla_agent/ to agents/<agent_name>/
  2. Rename files following the pattern <name>_schemas.py, etc.
  3. State          — add relevant domain fields
  4. AgentOutput    — define the structured output fields
  5. Prompt         — fill in the 5 XML sections with the agent's context
  6. Tool(s)        — implement the required tools
  7. context_node   — adapt or remove the pre-processing logic
  8. builder.py     — adjust nodes, edges, and routing as needed
  9. settings.py    — add new environment variables to Settings

================================================================================
