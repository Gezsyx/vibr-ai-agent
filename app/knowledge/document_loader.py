from pathlib import Path


KNOWLEDGE_BASE_DIR = Path("knowledge_base")


def load_documents():

    documents = []

    for file_path in KNOWLEDGE_BASE_DIR.rglob("*.md"):

        content = file_path.read_text(
            encoding="utf-8"
        )

        if not content.strip():
            continue

        documents.append({
            "title": file_path.stem.replace("_", " ").title(),
            "content": content,
            "category": file_path.parent.name,
            "source": str(file_path)
        })

    return documents