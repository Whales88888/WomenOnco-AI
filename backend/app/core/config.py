from pathlib import Path
from pydantic import BaseModel


BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_DB_PATH = BASE_DIR / "womenonco.db"


class Settings(BaseModel):
    app_name: str = "WomenOnco AI"
    app_version: str = "1.0.0"
    app_description: str = (
        "Integrated Women's Cancer Intelligence & Research Platform "
        "(Breast, Cervical, Ovarian, Endometrial) spanning 5 tiers: "
        "Foundation, Clinical AI, Precision Oncology, Cancer Evolution, and Frontier Research."
    )
    database_url: str = f"sqlite:///{DEFAULT_DB_PATH}"
    clinical_disclaimer: str = (
        "Decision-support and research platform only. Does not replace licensed "
        "physicians, biopsy/pathology confirmation, or clinical trials."
    )


settings = Settings()
