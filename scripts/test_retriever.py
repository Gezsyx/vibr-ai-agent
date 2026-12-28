
import asyncio
import selectors

from app.knowledge.retriever import knowledge_retriever


async def test_retriever():
    query = "Apakah Vibr bisa membalas komentar?"

    print(f"\nQuery: {query}")
    print("\nSearching knowledge base...\n")

    try:
        results = await knowledge_retriever.search(
            query=query,
            limit=5,
            threshold=0.65
        )

        if not results:
            print("No relevant documents found.")
            return

        print(f"Found {len(results)} relevant chunks.\n")

        for index, result in enumerate(results, start=1):
            print(f"--- Result {index} ---")
            print(f"Title      : {result['title']}")
            print(f"Category   : {result['category']}")
            print(f"Source     : {result['source']}")
            print(f"Similarity : {result['similarity']:.4f}")
            print(f"Content    : {result['content']}")
            print()

    except Exception as error:
        print(f"Retriever error: {error}")


if __name__ == "__main__":
    asyncio.run(
        test_retriever(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        )
    )
