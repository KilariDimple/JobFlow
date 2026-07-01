import logging
from pathlib import Path
import pandas as pd
import chromadb
import uuid

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
CSV_PATH = PROJECT_ROOT / "app" / "resource" / "my_portfolio.csv"
VECTORSTORE_PATH = str(PROJECT_ROOT / "vectorstore")


class Portfolio:
    def __init__(self, file_path: str | None = None):
        self.file_path = file_path or str(CSV_PATH)
        self.chroma_client = chromadb.PersistentClient(VECTORSTORE_PATH)
        self.collection = self.chroma_client.get_or_create_collection(name="portfolio")

    def load_portfolio(self):
        """Load portfolio from CSV if ChromaDB collection is empty."""
        if self.collection.count() == 0:
            csv_path = Path(self.file_path)
            if csv_path.exists():
                data = pd.read_csv(self.file_path)
                for _, row in data.iterrows():
                    self.collection.add(
                        documents=[str(row["Techstack"])],
                        metadatas=[{"links": str(row["Links"])}],
                        ids=[str(uuid.uuid4())],
                    )
                logger.info(f"Loaded {len(data)} portfolio entries from CSV.")
            else:
                logger.warning(f"Portfolio CSV not found at {csv_path}. Collection will be empty until GitHub sync.")

    def load_projects_from_db(self, db):
        """Reload ChromaDB from DB projects (used after GitHub sync)."""
        from backend.models import Project
        projects = db.query(Project).all()
        if not projects:
            logger.info("No projects in DB to load into ChromaDB.")
            return
        # Delete and recreate collection to avoid stale entries
        self.chroma_client.delete_collection("portfolio")
        self.collection = self.chroma_client.get_or_create_collection(name="portfolio")
        for project in projects:
            techstack = project.techstack or project.description or project.name
            self.collection.add(
                documents=[str(techstack)],
                metadatas=[{"links": project.url or ""}],
                ids=[str(uuid.uuid4())],
            )
        logger.info(f"Loaded {len(projects)} projects from DB into ChromaDB.")

    def query_links(self, skills: list[str]) -> list:
        """Query ChromaDB for the most relevant portfolio links given a list of skills."""
        if not skills:
            return []
        if self.collection.count() == 0:
            return []
        try:
            return self.collection.query(query_texts=skills, n_results=2).get("metadatas", [])
        except Exception as e:
            logger.error(f"Portfolio query failed: {e}")
            return []
