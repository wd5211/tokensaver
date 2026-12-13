# TokenSaver self-tests (no network, no uAgents needed for logic tests).
# Run: python test_agent.py   -> all assertions must pass.

from logic import handle, parse_request
from prices import compare

# 1) Three judge demo examples must reproduce exactly.
r = compare("claude-fable-5", 10)
assert r["current_monthly_usd"] == 90.00 and r["recommended"]["model"] == "claude-opus-5-5"
assert r["recommended"]["monthly_usd"] == 36.00 and r["recommended"]["save_monthly_usd"] == 54.00
assert r["recommended"]["save_pct"] == 60.0

r = compare("gpt-6-sol", 20)
assert r["current_monthly_usd"] == 60.00 and r["recommended"]["model"] == "gpt-5.5"
assert r["recommended"]["monthly_usd"] == 30.00 and r["recommended"]["save_pct"] == 50.0

r = compare("claude-sonnet-5", 10)
assert r["current_monthly_usd"] == 22.60 and r["recommended"]["model"] == "deepseek-v4-pro"
assert r["recommended"]["monthly_usd"] == 8.90 and r["recommended"]["save_monthly_usd"] == 13.70
assert r["recommended"]["save_pct"] == 60.6

# 2) Parsing: model, usage formats, ratio.
assert parse_request("I use claude-fable-5, about 10M tokens a month")[:2] == ("claude-fable-5", 10.0)
assert parse_request("gpt-6-sol 20 million tokens for coding")[:2] == ("gpt-6-sol", 20.0)
assert parse_request("kimi-k3, 500k tokens")[1] == 0.5
assert parse_request("glm-5.3 10000000 tokens")[1] == 10.0
assert parse_request("claude-sonnet-5 10M, input:output 1:1")[2] == 0.5
assert parse_request("hello there")[0] is None

# 3) End-to-end replies contain savings + config + honesty notes, no real key.
out = handle("I use claude-fable-5, about 10M tokens a month, mostly chat. How much could I save?")
for needle in ("$90.00", "claude-opus-5-5", "$36.00", "$54.00", "60.0%",
               "https://aliyun5211.top/v1", "YOUR_API_KEY", "2026-12-13", "A/B test"):
    assert needle in out, needle

out = handle("I use gpt-6-sol, 20M tokens a month for coding. Recommend a cheaper equivalent and give me the config.")
assert "$60.00" in out and "gpt-5.5" in out and "$30.00" in out

out = handle("I use claude-sonnet-5, 10M tokens. Show the math.")
assert "$22.60" in out and "deepseek-v4-pro" in out and "$13.70" in out and "The math" in out

# 3b) Regression (feedback @xiyan 2026-12-13): ASI:One prefixes the agent
# address, whose "...2m" tail was parsed as 2M usage; a 2:1 split displayed
# as 3:1. Two-digit totals and explicit ratios must parse and display exactly.
ADDR = "@agent1q04fg0pve09x6w2k4zxlzzjwj9s57vxasc7ekfvur30l5uc4d4g7kgrtu2m"
assert parse_request(f"{ADDR} I use gpt-6-sol, 12M tokens a month for coding")[:2] == ("gpt-6-sol", 12.0)
assert parse_request("I use claude-fable-5, 12M tokens/month")[:2] == ("claude-fable-5", 12.0)
assert parse_request("claude-fable-5, 120M tokens/month")[1] == 120.0
assert parse_request("claude-fable-5, 12.5M tokens/month")[1] == 12.5
m12, t12, s12 = parse_request(f"{ADDR} claude-fable-5, 12M tokens/month, input:output 2:1")
assert (m12, t12) == ("claude-fable-5", 12.0) and abs(s12 - 2 / 3) < 1e-9
out = handle(f"{ADDR} I use claude-fable-5, 12M tokens/month, input:output 2:1")
assert out.startswith("Parsed: claude-fable-5, 12M tokens/month, input:output 2:1"), out
assert "$126.00" in out  # 12M at 2:1, not 2M and not default 3:1 ($108.00)
out = handle("I use claude-fable-5, 12M tokens/month")
assert out.startswith("Parsed: claude-fable-5, 12M tokens/month, input:output 3:1"), out
assert "$108.00" in out

# 4) Fallbacks: unknown model asks, missing usage assumes + says so.
assert "Which model" in handle("how much can I save?")
assert "assumed" in handle("I use kimi-k3")
assert "not in my price table" in compare("no-such-model", 10)["error"]

print("All TokenSaver self-tests passed.")
