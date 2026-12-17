from app.core.exceptions import ApplicationError
class ChatThreadNotFound(ApplicationError):
    """会话不存在 或者 不属于当前用户"""

    status_code: int = 400                # 默认状态码
    code: str = "CHAR_THREAD_NOT_FOUND"       # 默认异常code
    message: str = "会话不存在 或者 不属于当前用户"        # 默认异常提示