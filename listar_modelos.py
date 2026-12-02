from dotenv import load_dotenv
from google import genai

load_dotenv()
client = genai.Client()

for modelo in client.models.list():
    if "generateContent" in (modelo.supported_actions or []):
        print(modelo.name)