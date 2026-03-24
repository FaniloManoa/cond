from pydantic import BaseModel
from typing import List, Optional

# --- Category Schemas ---
class CategoryBase(BaseModel):
    name: str
    code: str
    description: Optional[str] = None

class CategoryCreate(CategoryBase):
    pass

class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None

class Category(CategoryBase):
    id: int
    class Config:
        from_attributes = True

# --- Commission Type (ComType) Schemas ---
class ComTypeBase(BaseModel):
    name: str
    code: str
    description: Optional[str] = None

class ComTypeCreate(ComTypeBase):
    pass

class ComTypeUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None

class ComType(ComTypeBase):
    id: int
    class Config:
        from_attributes = True

# --- Operation Type Schemas ---
class OperationTypeBase(BaseModel):
    name: str
    code: str
    description: Optional[str] = None

class OperationTypeCreate(OperationTypeBase):
    commission_ids: List[int] = []

class OperationTypeUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    description: Optional[str] = None
    commission_ids: Optional[List[int]] = None

class OperationType(OperationTypeBase):
    id: int
    commissions: List[ComType]
    class Config:
        from_attributes = True

# --- Commission Config Schemas ---
class CommissionConfigBase(BaseModel):
    com_type_id: int
    is_enabled: bool = True
    is_percentage: bool = True
    percentage_value: float = 0.0
    fixed_amount: float = 0.0
    has_floor: bool = False
    floor: float = 0.0
    has_ceiling: bool = False
    ceiling: float = 0.0

class CommissionConfigCreate(CommissionConfigBase):
    client_id: Optional[int] = None
    category_id: Optional[int] = None

class CommissionConfig(CommissionConfigBase):
    id: int
    client_id: Optional[int]
    category_id: Optional[int]
    com_type_rel: Optional[ComType] = None
    class Config:
        from_attributes = True

# --- Client Schemas ---
class ClientBase(BaseModel):
    identifier: Optional[str] = None
    name: str
    activity: str
    category_id: int

class ClientCreate(ClientBase):
    pass

class Client(ClientBase):
    id: int
    category_rel: Optional[Category] = None
    class Config:
        from_attributes = True

# --- Fee Calculation Schemas ---
class FeeCalculationRequest(BaseModel):
    client_id: int
    amount: float
    operation_code: str # Now we calculate by Operation Code (which groups multiple commissions)
    exchange_rate: Optional[float] = 1.0

class CommissionResult(BaseModel):
    com_type_code: str
    com_type_name: str
    fee: float
    description: str
    is_specific: bool = False

class FeeCalculationResponse(BaseModel):
    operation_code: str
    operation_name: str
    total_fee: float
    details: List[CommissionResult]
