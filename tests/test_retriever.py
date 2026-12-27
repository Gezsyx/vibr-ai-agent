
import asyncio
import selectors

from app.knowledge.retriever import knowledge_retriever


async def main():

    query = "Apa itu aplikasi Vibr?"

    results = await knowledge_retriever.search(
        query=query,
        limit=5,
        threshold=0.0
    )

    print("\nQUERY:")
    print(query)

    print("\nHASIL RETRIEVAL:")

    if not results:
        print("Tidak ada dokumen ditemukan.")
        return

    for index, item in enumerate(results, start=1):
        print(f"\n--- RESULT {index} ---")
        print(f"Title      : {item['title']}")
        print(f"Category   : {item['category']}")
        print(f"Similarity : {item['similarity']:.4f}")
        print(f"Content    : {item['content']}")


if __name__ == "__main__":
    asyncio.run(
        main(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        )
    )
