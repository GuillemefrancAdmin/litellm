# Gateway configs

This folder holds proxy configs only, never tests. `stage_mirror_ci_config.yml` is the config the main e2e suites run against, and `tests/e2e/other/test_config_models_ready_e2e.py` checks that every group it declares is loaded and passes a real health check. Before you rename, remove or repoint a group below, grep `tests/e2e` for its name, because tests address these groups by name and a rename breaks them silently until the nightly run

## Model groups in `stage_mirror_ci_config.yml`

Each group exists for a reason a test depends on. Keep that reason true when you change one

| Group | Deployment | Why it is there | Main users |
|---|---|---|---|
| `gpt-5.5` | `openai/gpt-5.5` | The cheap OpenAI chat model. `CHEAP_OPENAI_MODEL` in `e2e_config.py` defaults to it, so any test that needs "an OpenAI model that answers" uses it | access_control, management, budgets, router fallbacks and complexity routing, chat completions regression |
| `claude-haiku-4-5` | `anthropic/claude-haiku-4-5` | The cheap Anthropic chat model. `CHEAP_ANTHROPIC_MODEL` defaults to it. It is also the Anthropic cell of the Claude Code matrix | claude_code, a2a, llm_translation conversational matrix, budgets and rate limits |
| `gemini-3.8-flash` | `gemini/gemini-3.8-flash` | The Gemini model on Google AI Studio, the cheapest model with wide feature support, so most suites use it as their default model | guardrails, batches, logging (prometheus), management, passthrough, token counter |
| `gemini-3.8-flash-vertex` | `vertex_ai/gemini-3.8-flash` | The same Gemini model served through Vertex AI. It exists so a test can compare the AI Studio and Vertex routes for one model, which take different auth and URL paths in LiteLLM | `test_token_counter_gemini_contents_e2e.py` |
| `e2e-alias-rl-target` | `anthropic/claude-haiku-4-5` | A private copy of the cheap Anthropic model carrying `default_api_key_rpm_limit: 3`. `router_settings.model_group_alias` maps `e2e-alias-rl-alias` to it. It has its own group so the 3 rpm limit never throttles other tests that use `claude-haiku-4-5` | `quota_management/ratelimit/test_model_group_alias_rate_limit_e2e.py` |
| `openai-text-embedding-3-small` | `openai/text-embedding-3-small` | The embedding model, so `/embeddings` spend and access checks have a non-chat deployment to call. Its health check runs as an embedding because the mode comes from the cost map | spend_tracking, access_control |

The deployments' provider ids should be the latest cheap model in each family, checked against `model_prices_and_context_window.json`. When you bump one, bump `e2e-alias-rl-target` together with `claude-haiku-4-5` so the two Anthropic groups never drift apart. Keep the group names unchanged unless you update every test that uses them in the same PR

## Other blocks that tests depend on

`search_tools` declares `e2e-search` on Perplexity, and `websearch_interception_params` points Bedrock web search at it. `test_bedrock_web_search_server_tool_e2e.py` and `test_websearch_interception_session_e2e.py` use both

`files_settings` and `finetune_settings` give the batches and files suites their OpenAI, Azure and Vertex upload targets, since those uploads are routed by `custom_llm_provider` and never pass a deployment from `model_list`

## Environment variables

Every key is read through `os.environ/`. The proxy needs `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `VERTEXAI_PROJECT`, `VERTEXAI_CREDENTIALS`, `PERPLEXITY_API_KEY`, `AZURE_API_BASE`, `AZURE_API_KEY` and `GCS_BUCKET_NAME`. A missing variable does not stop the proxy from booting. It shows up later as an unhealthy deployment, which the config readiness test reports by group name
