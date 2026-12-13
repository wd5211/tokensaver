# TokenSaver conversation logic (no uAgents dependency, unit-testable).
# agent.py wraps handle() in the Agent Chat Protocol for ASI:One / Agentverse.

import re
from fractions import Fraction

from prices import PRICES, PRICE_SOURCE, PRICE_VERIFIED_DATE, compare, drop_in_config

HELP = (
    "Hi, I'm TokenSaver. Tell me the model you use today and your monthly usage, "
    "and I'll compare real prices, recommend a cheaper same-tier model, show your "
    "exact monthly savings, and generate drop-in config.\n"
    "Example: \"I use claude-fable-5, about 10M tokens a month, mostly chat. "
    "How much could I save?\"\n"
    f"Known models: {', '.join(sorted(PRICES))}.\n"
    "Optional: input:output ratio (default 3:1), task type (chat / coding / reasoning / long-form)."
)


def parse_request(text: str):
    """Extract (model, total_m_tokens, input_share) from natural language.
    Missing pieces come back as None so the caller can ask / apply defaults."""
    low = text.lower()
    # Strip @agent1... mentions / bare agent addresses first: ASI:One prefixes
    # messages with the agent address, whose tail (e.g. "...grtu2m") was being
    # parsed as a 2M-token usage, shadowing the real figure (feedback 2026-12-13).
    low = re.sub(r"@?agent1[a-z0-9]+", " ", low)
    # Longest model name first so e.g. deepseek-v4-pro wins over shorter names.
    model = next((m for m in sorted(PRICES, key=len, reverse=True) if m in low), None)

    # (?<![a-z0-9.]) keeps numbers glued inside identifiers (addresses, model
    # names) from matching; multi-digit totals like 12M / 120M parse in full.
    total = None
    m = re.search(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s*(b|billion)\b", low)
    if m:
        total = float(m.group(1)) * 1000
    if total is None:
        m = re.search(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s*(m|million|百万)\b", low)
        if m:
            total = float(m.group(1))
    if total is None:
        m = re.search(r"(?<![a-z0-9.])(\d+(?:\.\d+)?)\s*(k|thousand|千)\b", low)
        if m:
            total = float(m.group(1)) / 1000
    if total is None:
        m = re.search(r"(?<![a-z0-9.])(\d{6,})\s*tokens?", low)
        if m:
            total = int(m.group(1)) / 1_000_000

    input_share = 0.75
    r = re.search(r"(\d+(?:\.\d+)?)\s*[:：]\s*(\d+(?:\.\d+)?)", low)
    if r:
        a, b = float(r.group(1)), float(r.group(2))
        if a + b > 0:
            input_share = a / (a + b)
    return model, total, input_share


def handle(text: str) -> str:
    text = (text or "").strip()
    if not text or text.lower() in ("hi", "hello", "help", "你好", "帮助"):
        return HELP
    model, total, input_share = parse_request(text)
    if not model:
        return (
            "Which model do you use today? For example claude-fable-5, gpt-6-sol or kimi-k3 — "
            "plus your rough monthly usage, e.g. \"10M tokens a month\".\n"
            f"Known models: {', '.join(sorted(PRICES))}."
        )
    assumed = total is None
    if assumed:
        total = 10.0
    r = compare(model, total, input_share)
    if "error" in r:
        return r["error"]
    rec, alt = r["recommended"], r.get("alternative")
    # Exact ratio display: the old round(share*4) turned a real 2:1 split into
    # a displayed 3:1 (feedback 2026-12-13), even though the math used 2:1.
    frac = Fraction(input_share).limit_denominator(20)
    ratio = f"{frac.numerator}:{frac.denominator - frac.numerator}"
    lines = [
        f"Parsed: {model}, {total:g}M tokens/month, input:output {ratio} "
        f"({input_share * 100:.1f}% input / {(1 - input_share) * 100:.1f}% output)"
        + (" — usage assumed, tell me your real number to refine" if assumed else "")
        + ". If that looks wrong, restate it and I'll recalculate.",
        f"Current: {model} at {total:g}M tokens/month (input:output {ratio})"
        f" = about ${r['current_monthly_usd']:.2f}/month.",
        f"Recommended same-tier switch: {rec['model']} = about ${rec['monthly_usd']:.2f}/month. "
        f"You save ${rec['save_monthly_usd']:.2f}/month ({rec['save_pct']}%), "
        f"${rec['save_yearly_usd']:.2f}/year.",
    ]
    if alt:
        lines.append(
            f"Backup option: {alt['model']} = about ${alt['monthly_usd']:.2f}/month "
            f"(save ${alt['save_monthly_usd']:.2f}/month, {alt['save_pct']}%)."
        )
    inp, out = PRICES[model]
    rin, rout = PRICES[rec["model"]]
    lines += [
        "The math (reproducible): monthly cost = total tokens x "
        f"(input share x input price + output share x output price). "
        f"{model} is ${inp}/${out} per 1M tokens (in/out); {rec['model']} is ${rin}/${rout}.",
        f"Prices re-verified on {PRICE_VERIFIED_DATE} from {PRICE_SOURCE}. "
        "Same-tier/close recommendation, not guaranteed equivalent — A/B test with small traffic first, "
        "and check live prices before switching.",
        "Drop-in config:\n" + drop_in_config(rec["model"]),
        "Try it: https://aliyun5211.top — create your own API key there; never share it with anyone, including me.",
    ]
    return "\n".join(lines)
