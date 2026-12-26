from dotenv import load_dotenv
from langchain_core.runnables import RunnableConfig
from langfuse import get_client
from langfuse.langchain import CallbackHandler

load_dotenv()
langfuse = get_client()


def langfuse_config(
    session_id: str | None = None,
    user_id: str | None = None,
) -> RunnableConfig:

    return {
        "callbacks": [CallbackHandler()],
        "run_name": "multi-agent-research-pipeline",
        "metadata": {
            "langfuse_tags": ["research", "langgraph"],
            "langfuse_session_id": session_id,
            "langfuse_user_id": user_id,
        },
    }