
from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func

from database import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)

    filename = Column(String(255), nullable=False)

    document_type = Column(String(100), nullable=True)

    extracted_information = Column(Text, nullable=True)

    extracted_text = Column(Text, nullable=True)

    upload_date = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
