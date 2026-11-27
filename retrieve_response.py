
from openai import OpenAI

client = OpenAI()

response_id = "resp_abc123..."

response = client.responses.retrieve(response_id)

print(response.model_dump_json(indent=2))
