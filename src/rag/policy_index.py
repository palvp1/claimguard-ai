from pathlib import Path
import os
import json
import hashlib
import re

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma


# ==================================================
# 1. CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env")

POLICY_DIR = ROOT / "data" / "policies"
VECTOR_DIR = ROOT / "vector_store"

COLLECTION_NAME = "insurance_policies"

EMBEDDING_MODEL = os.getenv(
    "OPENAI_EMBEDDING_MODEL",
    "text-embedding-3-small"
)


# ==================================================
# 2. EMBEDDING MODEL
# ==================================================

def get_embeddings():

    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError(
            "OPENAI_API_KEY is not configured."
        )

    return OpenAIEmbeddings(
        model=EMBEDDING_MODEL
    )


# ==================================================
# 3. LOAD POLICY CATALOG
# ==================================================

def load_policy_catalog():

    path = POLICY_DIR / "policy_catalog.json"

    return json.loads(
        path.read_text(encoding="utf-8")
    )


# ==================================================
# 4. SECTION-BASED DOCUMENT CHUNKING
# ==================================================

def load_policy_documents():

    documents = []

    for policy in load_policy_catalog():

        policy_id = policy["policy_id"]

        path = POLICY_DIR / f"{policy_id}.txt"

        content = path.read_text(
            encoding="utf-8"
        )

        sections = re.split(
            r"(?m)(?=^SECTION \d+:)",
            content
        )

        for index, section in enumerate(sections):

            section = section.strip()

            if not section:
                continue

            heading = section.splitlines()[0]

            contextual_text = (
                f"Policy ID: {policy_id}\n"
                f"Service: {policy['service']}\n"
                f"Procedure Code: "
                f"{policy['procedure_code']}\n"
                f"Version: {policy['version']}\n\n"
                f"{section}"
            )

            documents.append(
                Document(
                    page_content=contextual_text,
                    metadata={
                        "policy_id": policy_id,
                        "service": policy["service"],
                        "procedure_code":
                            policy["procedure_code"],
                        "version": policy["version"],
                        "section": heading,
                        "chunk_index": index,
                        "source": path.name,
                        "synthetic": True
                    }
                )
            )

    return documents


# ==================================================
# 5. VECTOR DATABASE
# ==================================================

def get_vector_store():

    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=str(VECTOR_DIR)
    )


# ==================================================
# 6. BUILD POLICY INDEX
# ==================================================

def build_policy_index():

    documents = load_policy_documents()

    store = get_vector_store()

    ids = []

    for document in documents:

        identifier = (
            f"{document.metadata['policy_id']}-"
            f"{document.metadata['chunk_index']}"
        )

        ids.append(
            hashlib.sha256(
                identifier.encode()
            ).hexdigest()
        )

    # Remove stale chunks when policies change.
    existing_ids = store.get()["ids"]

    stale_ids = list(
        set(existing_ids) - set(ids)
    )

    if stale_ids:
        store.delete(ids=stale_ids)

    # Stable IDs prevent duplicate indexing.
    store.add_documents(
        documents=documents,
        ids=ids
    )

    return {
        "policies": len(load_policy_catalog()),
        "indexed_chunks": len(documents),
        "stored_vectors": len(store.get()["ids"]),
        "embedding_model": EMBEDDING_MODEL,
        "collection": COLLECTION_NAME
    }


# ==================================================
# 7. COMMAND-LINE EXECUTION
# ==================================================

if __name__ == "__main__":

    print("\n" + "=" * 60)
    print("CLAIMGUARD AI - POLICY INDEXING ENGINE")
    print("=" * 60)

    result = build_policy_index()

    for key, value in result.items():

        print(
            f"{key.replace('_', ' ').title()}: "
            f"{value}"
        )

    print("\nVector database location:")
    print(VECTOR_DIR)

    print("\n" + "=" * 60)
    print("POLICY INDEX CREATED SUCCESSFULLY")
    print("=" * 60)
