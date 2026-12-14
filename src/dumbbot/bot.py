import logging
import random

import discord

from dumbbot.config import Config
from dumbbot.llm import DEFAULT_SYSTEM_PROMPT, QwenEngine
from dumbbot.memory import ChatMemory

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = DEFAULT_SYSTEM_PROMPT


class DumbBot(discord.Client):
    def __init__(self, config: Config, engine: QwenEngine):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)

        self.config = config
        self.engine = engine
        self.memory = ChatMemory(config.memory_max_messages)
        self.tree = discord.app_commands.CommandTree(self)
        self._busy_channels: set[int] = set()

        self._register_commands()

    async def setup_hook(self) -> None:
        await self.tree.sync()
        logger.info("Slash commands synced.")

    def _register_commands(self) -> None:
        @self.tree.command(name="dumb", description="Say something dumb to the bot")
        @discord.app_commands.describe(message="What to say")
        async def dumb(interaction: discord.Interaction, message: str):
            await interaction.response.defer()
            reply = await self._chat(
                interaction.channel.id, message, interaction.user.display_name
            )
            await interaction.followup.send(
                reply or "*...the bot had nothing dumb to say.*"
            )

        @self.tree.command(
            name="clearchat", description="Clear the bot's memory for this channel"
        )
        async def clearchat(interaction: discord.Interaction):
            self.memory.clear(interaction.channel.id)
            await interaction.response.send_message("Memory wiped for this channel.")

        @self.tree.command(name="ping", description="Pong")
        async def ping(interaction: discord.Interaction):
            await interaction.response.send_message("Pong!")

    def _clean_content(self, message: discord.Message) -> str:
        """Strip the bot's own mention(s) from a message."""
        content = message.content
        if self.user is not None:
            content = content.replace(f"<@{self.user.id}>", "").replace(
                f"<@!{self.user.id}>", ""
            )
        return content.strip()

    def _should_respond(self, message: discord.Message) -> bool:
        me = self.user
        if me is None:
            return False
        if message.reference and message.reference.message_id:
            # replying to one of the bot's messages -> always respond
            return True
        if message.mentions and any(m.id == me.id for m in message.mentions):
            return True
        if self.config.require_mention:
            return False
        return not message.author.bot

    async def _chat(self, channel_id: int, user_text: str, user_name: str) -> str:
        history = self.memory.get(channel_id)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            *history,
            {"role": "user", "content": user_text},
        ]

        reply = await self._run_in_thread(self.engine.generate, messages)
        self.memory.add(channel_id, "user", f"{user_name}: {user_text}")
        self.memory.add(channel_id, "assistant", reply)
        return reply

    async def _run_in_thread(self, fn, *args) -> str:
        """Run blocking torch generation without stalling the event loop."""
        import asyncio

        def _work():
            return fn(*args)

        try:
            return await asyncio.to_thread(_work)
        except Exception:
            logger.exception("Generation failed")
            return random.choice(
                [
                    "*dumbbot.exe stopped responding*",
                    "my brain glitched out",
                    "...",
                ]
            )

    async def on_ready(self) -> None:
        logger.info("Logged in as %s (%s)", self.user, self.user.id)
        await self.change_presence(activity=discord.Game(name="being dumb"))

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        if not message.guild:  # DMs optional — skip for now
            return
        if not self._should_respond(message):
            return

        content = self._clean_content(message)
        if not content:
            return

        channel_id = message.channel.id
        if channel_id in self._busy_channels:
            return  # avoid overlapping generations per channel

        self._busy_channels.add(channel_id)
        typing_channel = message.channel
        async with typing_channel.typing():
            try:
                reply = await self._chat(
                    channel_id, content, message.author.display_name
                )
            finally:
                self._busy_channels.discard(channel_id)

        # Discord messages cap at 2000 chars
        for chunk in (reply[i : i + 2000] for i in range(0, len(reply), 2000)):
            await message.reply(chunk)
