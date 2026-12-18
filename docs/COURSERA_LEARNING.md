# Coursera-informed agent operations

Studied 18 Dec 2026 from public official Coursera syllabi/descriptions for
courses Ahmed is enrolled in. No quizzes, assignments, certificates, course
text, or course code were used/copied. Concepts were re-implemented originally
with Python stdlib at zero cost.

## Sources
- IBM Building AI Agents and Agentic Workflows — https://www.coursera.org/specializations/building-ai-agents-and-agentic-workflows
- IBM RAG and Agentic AI — https://www.coursera.org/professional-certificates/ibm-rag-and-agentic-ai
- Large Language Models for Developers — https://www.coursera.org/specializations/large-language-models-developers
- AI Automation Engineer with n8n — https://www.coursera.org/specializations/ai-automation-engineer-n8n

## Concept map
| Course concept | zerofactory implementation |
|---|---|
| LangGraph state, cycles, conditional logic, memory | digest-verified checkpoints, resume, human interrupts in SQLite |
| Reflection/ReAct/routing | existing repair loop + crew routing; traces record each step |
| MCP/tool calling, permissions, user approval | allowlisted tool registry, schema validation, side-effect interrupt |
| RAG, vector search, metadata filtering, citations | local BM25-like project memory with metadata + citation IDs; embeddings optional later |
| Evaluation/RAGAS, guardrails, LLMOps | precision/recall@k, grounding support proxy, injection/secret guard, traces/metrics/cost=0 |
| n8n HITL, error recovery, monitoring, cost controls | signed approval payloads for external workflow tools; no auto-send/merge/deploy |

## CLI
```bash
python -m zerofactory.cli remember <project> "decision text"
python -m zerofactory.cli retrieve <project> "query"
python -m zerofactory.cli checkpoint <thread> plan '{"step":2}'
python -m zerofactory.cli resume <thread>
python -m zerofactory.cli guard "text to check"
python -m zerofactory.cli approval-payload <project> full-plan "summary"
python -m zerofactory.cli metrics <thread>
```

Limits: lexical retrieval is not semantic embeddings; grounding score is a
deterministic proxy, not RAGAS/LLM judge; MCP server/client transport and n8n
instance are adapters for later, approval payload is transport-neutral.
