import os

from langfuse import observe
from dotenv import load_dotenv

load_dotenv()
print(os.getenv("LANGFUSE_BASE_URL"))
@observe()
def generate_answer(question: str):

    answer = "---------Langfuse monitors LLM applications.------------"

    return answer


result = generate_answer(
    "--------What is Langfuse?--------"
)

print(result)