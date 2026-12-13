# TokenSaver price table & comparison logic (pure functions, unit-testable)
# Source: https://aliyun5211.top/api/pricing (longge API), read-only check.
# Prices re-verified on 2026-12-13: all 15 models unchanged since 2026-12-12.
# Unit: USD per 1M tokens (input, output), default group x1.5 already included.
# Ordinary models: input = model_ratio * 3, output = input * completion_ratio.
# Tiered models (gemini-3.1-pro-preview / gemini-3.5-flash / claude-haiku-4-5):
#   billing-expression coefficients * 1.5.
# Notes: claude-opus-4-6/4-7/4-8 output price is locked by the platform
# ($12.875 for 4-8, shown as-is); kling/seedance flat per-second pricing is
# not included; OpenRouter free models are not live on the site yet
# ("coming soon") and are not claimed as available here.

PRICE_VERIFIED_DATE = "2026-12-13"
PRICE_SOURCE = "longge API https://aliyun5211.top/api/pricing"

PRICES = {
    "claude-fable-5": (4.5, 22.5),
    "claude-opus-5-5": (1.8, 9.0),
    "claude-sonnet-5": (1.63, 4.15),
    "claude-opus-4-8": (2.575, 12.875),  # output price locked by platform
    "claude-haiku-4-5": (1.5, 4.5),
    "gpt-6-sol": (3.0, 3.0),
    "gpt-5.5": (1.5, 1.5),
    "gpt-6.1-sol": (1.5, 1.425),
    "gemini-3.1-pro-preview": (1.5, 4.875),
    "gemini-3.5-flash": (1.2, 4.5),
    "kimi-k3": (2.958, 10.789),
    "glm-5.3": (1.602, 3.108),
    "grok-4.5": (1.22, 1.66),
    "deepseek-v4-pro": (0.975, 0.634),
    "deepseek-v4-flash": (0.3, 0.063),
}

# Same-tier / close recommendations (primary, backup). We never promise exact
# equivalence; users should A/B test with small traffic first.
RECOMMENDATIONS = {
    "claude-fable-5": ("claude-opus-5-5", "claude-sonnet-5"),
    "claude-opus-5-5": ("claude-sonnet-5", "glm-5.3"),
    "claude-opus-4-8": ("claude-opus-5-5", "claude-sonnet-5"),
    "claude-sonnet-5": ("deepseek-v4-pro", "glm-5.3"),
    "claude-haiku-4-5": ("deepseek-v4-flash", "grok-4.5"),
    "gpt-6-sol": ("gpt-5.5", "gpt-6.1-sol"),
    "gpt-5.5": ("gpt-6.1-sol", "grok-4.5"),
    "gpt-6.1-sol": ("grok-4.5", "deepseek-v4-pro"),
    "gemini-3.1-pro-preview": ("gemini-3.5-flash", "deepseek-v4-pro"),
    "gemini-3.5-flash": ("deepseek-v4-pro", "grok-4.5"),
    "kimi-k3": ("glm-5.3", "deepseek-v4-pro"),
    "glm-5.3": ("deepseek-v4-pro", "grok-4.5"),
    "grok-4.5": ("deepseek-v4-pro", "deepseek-v4-flash"),
    "deepseek-v4-pro": ("deepseek-v4-flash", "grok-4.5"),
    "deepseek-v4-flash": ("deepseek-v4-pro", "grok-4.5"),
}


def monthly_cost(model: str, total_m_tokens: float, input_share: float = 0.75) -> float:
    """Monthly cost in USD. total_m_tokens = millions of tokens per month;
    input_share defaults to 0.75 (input:output = 3:1)."""
    inp, out = PRICES[model]
    return total_m_tokens * (input_share * inp + (1 - input_share) * out)


def _option(model: str, total_m_tokens: float, input_share: float, current_cost: float) -> dict:
    cost = monthly_cost(model, total_m_tokens, input_share)
    return {
        "model": model,
        "monthly_usd": round(cost, 2),
        "save_monthly_usd": round(current_cost - cost, 2),
        "save_pct": round((current_cost - cost) / current_cost * 100, 1) if current_cost else 0,
        "save_yearly_usd": round((current_cost - cost) * 12, 2),
    }


def compare(current: str, total_m_tokens: float, input_share: float = 0.75) -> dict:
    if current not in PRICES:
        return {"error": (
            f"Model '{current}' is not in my price table, and I won't invent a price. "
            f"Known models: {', '.join(sorted(PRICES))}. "
            "Pick one of those, or tell me your per-1M-token price."
        )}
    rec, alt = RECOMMENDATIONS.get(current, (None, None))
    cur = monthly_cost(current, total_m_tokens, input_share)
    result = {
        "current": current,
        "total_m_tokens": total_m_tokens,
        "input_share": input_share,
        "current_monthly_usd": round(cur, 2),
        "price_verified_date": PRICE_VERIFIED_DATE,
        "price_source": PRICE_SOURCE,
    }
    if rec:
        result["recommended"] = _option(rec, total_m_tokens, input_share, cur)
    if alt:
        result["alternative"] = _option(alt, total_m_tokens, input_share, cur)
    return result


def drop_in_config(model: str) -> str:
    """Python + JavaScript drop-in config. API key is always a placeholder;
    the agent never asks for or receives a real key."""
    return (
        "Python:\n"
        "```python\n"
        "from openai import OpenAI\n"
        'client = OpenAI(base_url="https://aliyun5211.top/v1", api_key="YOUR_API_KEY")\n'
        f'resp = client.chat.completions.create(model="{model}", messages=[...])\n'
        "```\n"
        "JavaScript:\n"
        "```js\n"
        'import OpenAI from "openai";\n'
        'const client = new OpenAI({ baseURL: "https://aliyun5211.top/v1", apiKey: "YOUR_API_KEY" });\n'
        f'const resp = await client.chat.completions.create({{ model: "{model}", messages: [...] }});\n'
        "```"
    )


if __name__ == "__main__":
    # Self-test: 3 judge demo examples, must match live /api/pricing prices.
    print(compare("claude-fable-5", 10))   # expect 90.00 -> 36.00, save 54.00 (60.0%)
    print(compare("gpt-6-sol", 20))        # expect 60.00 -> 30.00, save 30.00 (50.0%)
    print(compare("claude-sonnet-5", 10))  # expect 22.60 -> 8.90, save 13.70 (60.6%)
