from sqlalchemy import Column, Integer, String, ForeignKey, Boolean, Float, UniqueConstraint, Table
from sqlalchemy.orm import relationship
from database import Base

# Many-to-Many relationship between OperationType and CommissionType
operation_commissions = Table(
    'operation_commissions',
    Base.metadata,
    Column('operation_id', Integer, ForeignKey('operation_types.id'), primary_key=True),
    Column('commission_id', Integer, ForeignKey('commission_types.id'), primary_key=True)
)

class Category(Base):
    __tablename__ = "categories"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True) # e.g. "Corporate"
    code = Column(String, unique=True, index=True) # e.g. "CORP"
    description = Column(String, nullable=True)

    clients = relationship("Client", back_populates="category_rel")
    standard_commissions = relationship("CommissionConfig", back_populates="category_rel")

class ComType(Base):
    __tablename__ = "commission_types"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True) # e.g. "Transfer Fee"
    code = Column(String, unique=True, index=True) # e.g. "TRANSFER"
    description = Column(String, nullable=True)

    configs = relationship("CommissionConfig", back_populates="com_type_rel")
    operations = relationship("OperationType", secondary=operation_commissions, back_populates="commissions")

class OperationType(Base):
    __tablename__ = "operation_types"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True) # e.g. "Virement International"
    code = Column(String, unique=True, index=True) # e.g. "VIRE_INT"
    description = Column(String, nullable=True)

    commissions = relationship("ComType", secondary=operation_commissions, back_populates="operations")

class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)
    identifier = Column(String, unique=True, index=True, nullable=True)
    name = Column(String, index=True)
    activity = Column(String)
    category_id = Column(Integer, ForeignKey("categories.id"))

    category_rel = relationship("Category", back_populates="clients")
    specific_commissions = relationship("CommissionConfig", back_populates="client")


class CommissionConfig(Base):
    __tablename__ = "commission_configs"

    id = Column(Integer, primary_key=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id"), nullable=True) # NULL for global defaults
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=True) # Used if client_id is NULL
    com_type_id = Column(Integer, ForeignKey("commission_types.id"))
    
    is_enabled = Column(Boolean, default=True)
    is_percentage = Column(Boolean, default=True)
    percentage_value = Column(Float, default=0.0)
    fixed_amount = Column(Float, default=0.0)
    
    has_floor = Column(Boolean, default=False)
    floor = Column(Float, default=0.0)
    
    has_ceiling = Column(Boolean, default=False)
    ceiling = Column(Float, default=0.0)

    client = relationship("Client", back_populates="specific_commissions")
    category_rel = relationship("Category", back_populates="standard_commissions")
    com_type_rel = relationship("ComType", back_populates="configs")

    __table_args__ = (
        # Unique default per category and type
        UniqueConstraint('client_id', 'category_id', 'com_type_id', name='_client_type_uc'),
    )
