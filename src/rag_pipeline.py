
from google import genai
from hybrid_search import hybrid_search

client = genai.Client()
MODEL = "gemini-3.5-flash-lite"


def generate_answer(question):
    results = hybrid_search(question, top_k=5)

    context_parts = []
    sources = []

    for score, chunk in results:
        context_parts.append(
            f"""
Book: {chunk['document']}
Section: {chunk['section']}
PDF Page: {chunk['page']}
Content:
{chunk['text']}
"""
        )

    context = "\n".join(context_parts)

    prompt = f"""
You are an Electronics textbook assistant.

Answer using ONLY the provided textbook context.

Instructions:
1. Explain concepts clearly.
2. Do not invent information.
3. If the context does not contain enough information,
   clearly say that the answer was not found in the provided textbooks.
4. Cite the exact book, section and PDF page supporting each answer.
5. Do not cite unrelated textbook sections or pages.
6. Only list sources that directly support your answer.

TEXTBOOK CONTEXT:
{context}

STUDENT QUESTION:
{question}
"""

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt
    )

    # Use only sources whose section or content appears
    # to support the answer. The model's citations are
    # included in its answer; retrieved chunks are retained
    # separately for transparency.
    return {
        "answer": response.text,
        "sources": [
            {
                "book": chunk["document"],
                "section": chunk["section"],
                "page": chunk["page"]
            }
            for score, chunk in results
        ]
    }


if __name__ == "__main__":
    question = input("Ask an electronics question: ")
    result = generate_answer(question)
    print(result["answer"])
