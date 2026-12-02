
from google import genai

client = genai.Client()

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",    
    contents="Explain Kirchhoff's Voltage Law in simple words."
)

print(response.text)
