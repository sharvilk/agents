# Code that calls a language model

Load when the diff touches code that calls a language model, builds a prompt, or gives a model tools.

A model's input and output are untrusted data, even when the model is the project's own. Tag each finding with its
entry in the OWASP Top 10 for LLM Applications 2025 (<https://genai.owasp.org/llm-top-10/>): LLM01 Prompt Injection,
LLM02 Sensitive Information Disclosure, LLM03 Supply Chain, LLM04 Data and Model Poisoning, LLM05 Improper Output
Handling, LLM06 Excessive Agency, LLM07 System Prompt Leakage, LLM08 Vector and Embedding Weaknesses, LLM09
Misinformation, LLM10 Unbounded Consumption. There is a separate OWASP list for agentic applications; this pass does
not use it. Use the ordinary checks in `security.md` for everything that is not specific to a model (auth, injection
into the project's own queries, secrets).

Trace the path as the proof rule asks: which untrusted text reaches the prompt, or which model output reaches which
sink. A prompt injection cannot be fully prevented by wording, so the finding is about what the model's output is
allowed to do, not about how the prompt is phrased.

- **Untrusted content reaching a prompt** (LLM01). Direct injection: a user's text changes what the model does.
  Indirect injection: the model reads text from a source an outsider controls, such as a web page, a file, an email,
  a ticket, a PR description, a tool result or a retrieved document. Look for that text concatenated into the system
  or developer prompt, or placed where the model cannot tell it from an instruction. Expected: external content marked
  as untrusted data, and the model's power limited by the checks below. CRITICAL when the model also has tools or
  reads private data; IMPORTANT for a model that can only return text to the same user.
- **Model output used unescaped** (LLM05). Output placed into SQL, a shell command, HTML, `eval` or `Function`, a file
  path, a URL fetched server-side, a redirect, a template, or a deserializer. Treat it like request input: use bind
  parameters, an argument array with no shell, output escaping, an allow-list of paths and hosts, and a parsed and
  validated structure instead of free text. BLOCKER for SQL, shell, `eval` or a path reaching the file system;
  CRITICAL for HTML in a browser (see cross-site scripting in `security.md`).
- **Tools with open-ended scope, or no human approval** (LLM06). The three causes are excessive functionality,
  excessive permissions and excessive autonomy. Look for a general tool (a shell, an arbitrary HTTP or SQL tool, a
  file tool over the whole disk) where a narrow one would do; credentials broader than the task; and destructive or
  irreversible actions (delete, send, pay, publish, change permissions) that run with no human approval. Authorize in
  the downstream system with the caller's identity, never by trusting the model to decide whether an action is
  allowed. BLOCKER for an open-ended tool with write power driven by untrusted content; CRITICAL for a destructive
  action with no approval step; IMPORTANT for over-broad read access.
- **Secrets and personal data in prompts and logs** (LLM02, LLM07). An API key, token or password placed in a
  prompt or a system prompt (the model can be made to repeat it); personal or customer data sent to a model provider
  the project has not approved; whole prompts and responses written to logs. CRITICAL for a secret in a prompt.
  IMPORTANT for personal data, and say what the project's rules or privacy policy permit before raising it.
- **Unbounded token spend or loops** (LLM10). A request path with no cap on input size, output tokens or number of
  calls; an agent loop with no step limit or timeout; retries that re-send the whole context; a per-user path with no
  quota. Cost abuse and denial of service follow. IMPORTANT; CRITICAL on a public, unauthenticated route.
- **Retrieval that skips the caller's authorization** (LLM08). A vector store, search index or document retriever
  queried without a filter on the caller's tenant, owner or permission, so one user's question can pull another's
  documents into the prompt. The filter must be applied in the query, and not after the model has answered. Also
  check what is written into the store: user-supplied text that is later retrieved for other users is an indirect
  injection route. BLOCKER for cross-tenant retrieval of private data; IMPORTANT otherwise.
- **Model output trusted as a decision** (LLM05, LLM09). A model's answer used to approve, reject, route, price,
  moderate or grant access with no validation: no schema check, no allowed-values check, no fallback when the output
  is malformed, and no human review where a wrong answer is costly. Expect a parsed, validated structure, a safe
  default on failure (see fail-open in `security.md`), and a check by deterministic code for any security decision.
  CRITICAL when the decision is about access or money; IMPORTANT otherwise.

Do not raise a finding for a model that only suggests text to a human who reviews it before anything happens, unless
the text reaches a sink above. If the prompt text itself is the only change and no new input or output path appears,
say so and stop.
