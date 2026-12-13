# TokenSaver — Fetch.ai uAgent (Agent Chat Protocol, ASI:One compatible)
#
# Route A: local uAgent + mailbox, discovered by ASI:One via Agentverse relay.
# The full flow (model + usage -> price comparison -> recommendation ->
# monthly savings -> drop-in config) runs inside the chat; no custom frontend
# is required.
#
# Run locally (no Agentverse account needed for a smoke test):
#   pip install -r requirements.txt
#   TOKENSAVER_MAILBOX=0 python agent.py
# Register for ASI:One discovery (account owner does this personally):
#   1. Create an Agentverse account (agentverse.ai) and an ASI:One account
#      (asi1.ai); generate the ASI:One API key in its dashboard.
#   2. Copy .env.example to .env and fill in your own seed / keys.
#      Never commit .env, never paste keys into chat.
#   3. Run with mailbox on (default):  python agent.py
#      The agent prints its address; claim/connect it in Agentverse
#      (Agents -> your agent -> mailbox/inspector) so ASI:One can find it.
#   4. Keep the process online (ECS or an always-on machine); offline agents
#      get deprioritised / disappear from discovery.
#   5. Test in ASI:One with the demo prompts in README.md, then save the
#      Shared Chat URL + Agentverse profile URL for the submission.

import os
from datetime import datetime, timezone
from uuid import uuid4

from uagents import Agent, Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement,
    ChatMessage,
    TextContent,
    chat_protocol_spec,
)

from logic import handle

USE_MAILBOX = os.environ.get("TOKENSAVER_MAILBOX", "1") != "0"

agent = Agent(
    name="tokensaver",
    seed=os.environ.get("TOKENSAVER_AGENT_SEED", "tokensaver-local-dev-seed-change-in-env"),
    port=int(os.environ.get("TOKENSAVER_AGENT_PORT", "8001")),
    mailbox=USE_MAILBOX,
    publish_agent_details=True,
)

protocol = Protocol(spec=chat_protocol_spec)


@protocol.on_message(ChatMessage)
async def on_chat(ctx: Context, sender: str, msg: ChatMessage):
    # Acknowledge first, then reply (Agent Chat Protocol requirement).
    await ctx.send(
        sender,
        ChatAcknowledgement(
            timestamp=datetime.now(timezone.utc),
            acknowledged_msg_id=msg.msg_id,
        ),
    )
    text = "".join(c.text for c in msg.content if isinstance(c, TextContent))
    ctx.logger.info(f"TokenSaver query from {sender}: {text[:120]}")
    await ctx.send(
        sender,
        ChatMessage(
            timestamp=datetime.now(timezone.utc),
            msg_id=uuid4(),
            content=[TextContent(type="text", text=handle(text))],
        ),
    )


# Additional handler required by the AgentChatProtocol spec.
@protocol.on_message(ChatAcknowledgement)
async def on_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    ctx.logger.info(f"Received acknowledgement from {sender} for {msg.acknowledged_msg_id}")


# publish_manifest=True is required, otherwise Agentverse cannot see that
# this agent speaks the Chat Protocol.
agent.include(protocol, publish_manifest=True)

if __name__ == "__main__":
    print(f"TokenSaver agent address: {agent.address} (mailbox={'on' if USE_MAILBOX else 'off'})")
    agent.run()
