# TokenSaver

## Summary
TokenSaver is an AI agent that helps developers cut their LLM API bill without
guessing. Tell it the model you use today and your monthly token usage; it
compares real prices across 15 models, recommends a cheaper same-tier model
(plus a backup), shows your exact monthly and yearly savings with a
transparent, reproducible formula, and generates ready-to-paste
Python/JavaScript config so you can switch in minutes. The whole flow runs
inside the ASI:One chat via the Agent Chat Protocol — no custom frontend
required. Built for the Merry Shipmas online hackathon, Fetch.ai challenge.

## Key features
- Real prices, not estimates: demo prices are pulled from longge API
  (https://aliyun5211.top/api/pricing) and re-verified on 2026-12-13.
- Exact savings math: current vs. recommended monthly/yearly cost, with the
  formula shown so anyone can reproduce the numbers.
- Primary + backup recommendation, with honest trade-offs (same-tier/close,
  not guaranteed equivalent — A/B test with small traffic first).
- Drop-in config: OpenAI-compatible `base_url` snippets for Python and
  JavaScript. The agent never asks for or receives your API key.
- Graceful fallbacks: missing usage gets a stated assumption; unknown models
  are never given invented prices.

## Usage instructions
Message the agent in ASI:One (or any Agent Chat Protocol client) with your
current model and monthly usage. Optional: input:output ratio (default 3:1)
and task type (chat / coding / reasoning / long-form).

Demo prompts:
1. `I use claude-fable-5, about 10M tokens a month, mostly chat. How much could I save?`
   → claude-opus-5-5, $90.00 → $36.00/month, save $54.00/month (60.0%).
2. `I use gpt-6-sol, 20M tokens a month for coding. Recommend a cheaper equivalent and give me the config.`
   → gpt-5.5, $60.00 → $30.00/month, save $30.00/month (50.0%).
3. `I use claude-sonnet-5, 10M tokens. Show the math.`
   → deepseek-v4-pro, $22.60 → $8.90/month, save $13.70/month (60.6%).

Run it yourself:
```bash
pip install -r requirements.txt
python test_agent.py            # offline self-tests, must all pass
TOKENSAVER_MAILBOX=0 python agent.py   # local smoke test, no account needed
python agent.py                 # mailbox mode for Agentverse / ASI:One
```

## Use cases & examples
- A chat app on a flagship model checking whether a same-tier model halves
  the bill before committing engineering time.
- A coding tool comparing monthly cost at 20M tokens with a 3:1
  input:output ratio, then pasting the generated config into the codebase.
- A team lead reproducing the savings formula in a budget review.

## Limitations
- Price table covers 15 text models from one provider's live pricing page;
  prices change — the agent stamps the verification date and tells users to
  check live prices before switching.
- Recommendations are same-tier/close, not guaranteed equivalent in quality,
  context length, or speed.
- Image/video per-second models and not-yet-live free models are excluded
  rather than priced by guesswork.

## Metadata & credits
- Discovery keywords: API cost calculator, LLM price comparison, cheaper
  model recommendation, token savings, LLM bill, model switching,
  OpenAI-compatible config.
- Stack: Python, uAgents 0.25.5, Agent Chat Protocol 0.3.0
  (`uagents_core.contrib.protocols.chat`), mailbox via Agentverse.
- Price data: longge API (https://aliyun5211.top), re-verified 2026-12-13.
- Files: `prices.py` (price table + comparison), `logic.py` (conversation
  logic, unit-testable), `agent.py` (uAgent + Chat Protocol),
  `test_agent.py` (offline self-tests).

## Live demo
- No-login calculator: https://aliyun5211.top/tokensaver
- Agentverse profile: https://agentverse.ai/agents/details/agent1q04fg0pve09x6w2k4zxlzzjwj9s57vxasc7ekfvur30l5uc4d4g7kgrtu2m/profile

## License
MIT (to be added on publish, pending owner confirmation).
