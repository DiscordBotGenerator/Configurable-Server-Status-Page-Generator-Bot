import discord
from discord.ext import commands
import asyncio

class Status(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.status_message_id = None # Store the message ID for status updates
        self.status_channel_id = None # Store the channel ID for status updates
        self.update_task = None # Store the update task

    @commands.command(name='set_status_channel', help='Sets the channel for status updates.')
    @commands.has_permissions(administrator=True)
    async def set_status_channel(self, ctx, channel: discord.TextChannel):
        self.status_channel_id = channel.id
        await ctx.send(f'Status channel set to {channel.mention}')

    @commands.command(name='start_status_updates', help='Starts status updates in the designated channel.')
    @commands.has_permissions(administrator=True)
    async def start_status_updates(self, ctx):
        if self.status_channel_id is None:
            await ctx.send('Please set the status channel first using !set_status_channel.')
            return

        if self.update_task is not None and not self.update_task.done():
            await ctx.send('Status updates are already running.')
            return

        self.update_task = self.bot.loop.create_task(self.status_update_loop())
        await ctx.send('Status updates started.')

    @commands.command(name='stop_status_updates', help='Stops the status updates.')
    @commands.has_permissions(administrator=True)
    async def stop_status_updates(self, ctx):
        if self.update_task is None or self.update_task.done():
            await ctx.send('Status updates are not running.')
            return

        self.update_task.cancel()
        self.update_task = None
        await ctx.send('Status updates stopped.')

    async def status_update_loop(self):
        while True:
            try:
                channel = self.bot.get_channel(self.status_channel_id)
                if channel is None:
                    print("Status channel not found.  Disabling updates.")
                    if self.update_task is not None:
                         self.update_task.cancel()
                    return
                
                status_embed = self.create_status_embed()

                if self.status_message_id:
                    try:
                        message = await channel.fetch_message(self.status_message_id)
                        await message.edit(embed=status_embed)
                    except discord.NotFound:
                        # Message was deleted, create a new one
                        self.status_message_id = None
                        message = await channel.send(embed=status_embed)
                        self.status_message_id = message.id
                else:
                    message = await channel.send(embed=status_embed)
                    self.status_message_id = message.id
                await asyncio.sleep(60)  # Update every 60 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Error in status update loop: {e}")
                break # Stop the loop on error.

    def create_status_embed(self):
        guild = self.bot.guilds[0]  # Assuming only one guild.  Modify if needed.
        num_voice_channels = len(guild.voice_channels)
        num_members = guild.member_count
        num_active_threads = len([thread for thread in guild.threads if thread.is_active()])

        embed = discord.Embed(title='Server Status', color=discord.Color.green())
        embed.add_field(name='Voice Channels', value=str(num_voice_channels), inline=True)
        embed.add_field(name='Member Count', value=str(num_members), inline=True)
        embed.add_field(name='Active Threads', value=str(num_active_threads), inline=True)
        embed.timestamp = discord.utils.utcnow()
        return embed

async def setup(bot):
    await bot.add_cog(Status(bot))