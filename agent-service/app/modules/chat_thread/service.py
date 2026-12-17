from langchain.messages import HumanMessage, AIMessage
from sqlalchemy.ext.asyncio import AsyncSession
from langgraph.graph.state import CompiledStateGraph
from .repository import ChatThreadRepository
from .models import ChatThread
from .schemas import ChatHistoryResponse,ChatMessageResponse
from app.modules.chat_thread.exceptions import ChatThreadNotFound
class ChatThreadService:

    def __init__(self, session: AsyncSession,agent:CompiledStateGraph):
        self.session = session
        self.repository = ChatThreadRepository(session)
        self.agent = agent

    async def add(self, user_id: int , title: str):
        # 用上下文管理，开启事务，运行完成，自动commit，出现异常，自动rollback
        async with self.session.begin():
            # 创建对象，对象 映射 到数据库 一条数据
            chat_thread = ChatThread(user_id = user_id, title = title)
            # 新增对象，就是插入一条数据
            await self.repository.add(chat_thread)

            return chat_thread

    async def list_by_user(self,user_id:int):
        return await self.repository.list_by_user_id(user_id)

    async def rename(self,user_id:int, id: str, title: str):

        async with self.session.begin():

            chat_thread = await self.repository.required_owner(user_id,id)
            if not chat_thread:
                raise ChatThreadNotFound()

            chat_thread.title = title

            await  self.session.flush()
            await  self.session.refresh(chat_thread)

            return chat_thread

    async def delete(
            self,
            id: str,
            user_id:int
    ) -> None:
        async with self.session.begin():
            thread = await self.repository.required_owner(user_id,id)
            if thread is None:
                raise ChatThreadNotFound()

            # 2.删除Checkpointer中的会话状态
            await self.agent.checkpointer.adelete_thread(id)

            await self.repository.delete(thread)

    async def get_chat_history(self,user_id:int,thread_id:str):

        chat_thread = await  self.repository.required_owner(user_id,thread_id)
        if not chat_thread :
            raise ChatThreadNotFound()

        config = {"configurable":{"thread_id" : str(thread_id)}}
        state_snapshot = await  self.agent.aget_state(config)
        additional_infos = state_snapshot.values.get("additional_info", {})

        messages = []
        for message in state_snapshot.values.get("messages", []):
            if isinstance(message, HumanMessage):
                role = "user"
            elif isinstance(message, AIMessage):
                role = "assistant"
            else:
                continue

            if message.text:
                messages.append(
                    ChatMessageResponse(
                        role=role,
                        content=message.text,
                        additional_info=additional_infos.get(message.id)
                    )
                )

        # 5.处理interrupt
        interrupts = None
        if hasattr(state_snapshot, 'interrupts') and state_snapshot.interrupts:
            interrupts = state_snapshot.interrupts
        elif hasattr(state_snapshot, 'tasks') and state_snapshot.tasks:
            for task in state_snapshot.tasks:
                if hasattr(task, 'interrupts') and task.interrupts:
                    interrupts = task.interrupts
                    break

        return ChatHistoryResponse(
            thread_id=thread_id,
            messages=messages,
            interrupt=interrupts[0].value if interrupts else None
        )