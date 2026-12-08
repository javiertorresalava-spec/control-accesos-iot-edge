from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()

class Vivienda(Base):
    __tablename__ = "viviendas"

    id = Column(Integer, primary_key=True)
    numero_vivienda = Column(Integer)
    responsable = Column(String)
    estado = Column(String)