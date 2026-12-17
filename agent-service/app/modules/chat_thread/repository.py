from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import ChatThread


class ChatThreadRepository:

    def __init__(self, session:AsyncSession):
        self.session = session

    async def add(self, chat_thread: ChatThread):
        self.session. add(chat_thread)

    async def list_by_user_id(self, user_id: int):
        threads = await self.session.scalars(
            select(ChatThread)
            .where(ChatThread.user_id == user_id)
            .order_by(
                ChatThread.updated_at.desc(),
                    ChatThread.created_at.desc()
            )
        )

        return threads.all()

    async def required_owner(self,user_id: int,id: str) ->ChatThread:

        return  await self.session.scalar(
            select(ChatThread)
            .where(ChatThread.user_id == user_id,ChatThread.id == id)
        )

    async def delete(self, thread: ChatThread) -> None:
        await self.session.delete(thread)