from sqlalchemy.orm import Session
import models, schemas
from typing import List, Optional

# --- Category CRUD ---
def get_categories(db: Session):
    return db.query(models.Category).all()

def create_category(db: Session, cat: schemas.CategoryCreate):
    db_cat = models.Category(**cat.dict())
    db.add(db_cat)
    db.commit()
    db.refresh(db_cat)
    return db_cat

def update_category(db: Session, cat_id: int, cat: schemas.CategoryUpdate):
    db_cat = db.query(models.Category).filter(models.Category.id == cat_id).first()
    if not db_cat: return None
    for key, val in cat.dict(exclude_unset=True).items():
        setattr(db_cat, key, val)
    db.commit()
    db.refresh(db_cat)
    return db_cat

def delete_category(db: Session, cat_id: int):
    db_cat = db.query(models.Category).filter(models.Category.id == cat_id).first()
    if db_cat:
        db.delete(db_cat)
        db.commit()
    return db_cat

# --- Commission Type CRUD ---
def get_com_types(db: Session):
    return db.query(models.ComType).all()

def create_com_type(db: Session, ct: schemas.ComTypeCreate):
    db_ct = models.ComType(**ct.dict())
    db.add(db_ct)
    db.commit()
    db.refresh(db_ct)
    return db_ct

def update_com_type(db: Session, ct_id: int, ct: schemas.ComTypeUpdate):
    db_ct = db.query(models.ComType).filter(models.ComType.id == ct_id).first()
    if not db_ct: return None
    for key, val in ct.dict(exclude_unset=True).items():
        setattr(db_ct, key, val)
    db.commit()
    db.refresh(db_ct)
    return db_ct

def delete_com_type(db: Session, ct_id: int):
    db_ct = db.query(models.ComType).filter(models.ComType.id == ct_id).first()
    if db_ct:
        db.delete(db_ct)
        db.commit()
    return db_ct

# --- Operation Type CRUD ---
def get_operation_types(db: Session):
    return db.query(models.OperationType).all()

def create_operation_type(db: Session, op: schemas.OperationTypeCreate):
    db_op = models.OperationType(name=op.name, code=op.code, description=op.description)
    if op.commission_ids:
        commissions = db.query(models.ComType).filter(models.ComType.id.in_(op.commission_ids)).all()
        db_op.commissions = commissions
    db.add(db_op)
    db.commit()
    db.refresh(db_op)
    return db_op

def update_operation_type(db: Session, op_id: int, op: schemas.OperationTypeUpdate):
    db_op = db.query(models.OperationType).filter(models.OperationType.id == op_id).first()
    if not db_op: return None
    data = op.dict(exclude_unset=True)
    commission_ids = data.pop('commission_ids', None)
    
    for key, val in data.items():
        setattr(db_op, key, val)
        
    if commission_ids is not None:
        commissions = db.query(models.ComType).filter(models.ComType.id.in_(commission_ids)).all()
        db_op.commissions = commissions
        
    db.commit()
    db.refresh(db_op)
    return db_op

def delete_operation_type(db: Session, op_id: int):
    db_op = db.query(models.OperationType).filter(models.OperationType.id == op_id).first()
    if db_op:
        db.delete(db_op)
        db.commit()
    return db_op

# --- Client CRUD ---
def get_client(db: Session, client_id: int):
    return db.query(models.Client).filter(models.Client.id == client_id).first()

def get_clients(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.Client).offset(skip).limit(limit).all()

def create_client(db: Session, client: schemas.ClientCreate):
    client_data = client.dict()
    account_number = client_data.pop('account_number', None)
    account_currency = client_data.pop('account_currency', 'MGA')
    
    db_client = models.Client(**client_data)
    db.add(db_client)
    db.commit()
    db.refresh(db_client)
    return db_client

# --- Commission Logic ---
def get_effective_commission(db: Session, client_id: int, com_type_id: int):
    client = get_client(db, client_id)
    if not client:
        return None, False
    
    # 1. Specific override for this client
    specific = db.query(models.CommissionConfig).filter(
        models.CommissionConfig.client_id == client_id,
        models.CommissionConfig.com_type_id == com_type_id
    ).first()
    
    if specific:
        return specific, True
    
    # 2. Category default
    default = db.query(models.CommissionConfig).filter(
        models.CommissionConfig.client_id == None,
        models.CommissionConfig.category_id == client.category_id,
        models.CommissionConfig.com_type_id == com_type_id
    ).first()
    
    return default, False

def calculate_operation_fees(db: Session, client_id: int, operation_code: str, amount: float, exchange_rate: float = 1.0):
    client = get_client(db, client_id)
    op_type = db.query(models.OperationType).filter(models.OperationType.code == operation_code).first()
    
    if not client or not op_type:
        return None

    results = []
    total_fee = 0.0
    base_amount = amount * exchange_rate # Usually for cross-border/FX operations

    # Special logic for "FLAT" override - we look if a FLAT commission exists for this client or category
    # If FLAT is enabled and > 0, it might override others. 
    # For now, let's look for a commission type with code 'FLAT'
    flat_type = db.query(models.ComType).filter(models.ComType.code == 'FLAT').first()
    flat_active = False
    
    if flat_type:
        flat_config, _ = get_effective_commission(db, client_id, flat_type.id)
        if flat_config and flat_config.is_enabled:
            # If flat is active, some commissions might be bypassed (dynamic mapping could be better, but keeping simple for now)
            flat_active = True

    for com_type in op_type.commissions:
        # Check if this commission is bypassed by FLAT (e.g. standard transfer/exchanges)
        is_bypassable = com_type.code in ['TRANSFER', 'EXCHANGE_CESSION', 'EXCHANGE_VIREMENT']
        
        if flat_active and is_bypassable:
            results.append(schemas.CommissionResult(
                com_type_code=com_type.code,
                com_type_name=com_type.name,
                fee=0.0,
                description="Ignored - Flat Fee Active",
                is_specific=False
            ))
            continue

        config, is_specific = get_effective_commission(db, client_id, com_type.id)
        
        if config is None or not config.is_enabled:
            results.append(schemas.CommissionResult(
                com_type_code=com_type.code,
                com_type_name=com_type.name,
                fee=0.0,
                description="Disabled or not configured",
                is_specific=is_specific
            ))
            continue

        # Calculation
        calc_base = base_amount if com_type.code != 'SWIFT' else amount
        fee = 0.0
        
        # Explicit check to satisfy linter
        if config.is_percentage:
            fee = calc_base * (config.percentage_value / 100)
            if config.has_floor: fee = max(fee, config.floor)
            if config.has_ceiling: fee = min(fee, config.ceiling)
            desc = f"Percentage: {config.percentage_value}%"
        else:
            fee = config.fixed_amount
            desc = f"Fixed: {config.fixed_amount}"
        
        total_fee += fee
        results.append(schemas.CommissionResult(
            com_type_code=com_type.code,
            com_type_name=com_type.name,
            fee=fee,
            description=desc,
            is_specific=is_specific
        ))

    return schemas.FeeCalculationResponse(
        operation_code=op_type.code,
        operation_name=op_type.name,
        total_fee=total_fee,
        details=results
    )

def get_category_commissions(db: Session, category_id: int):
    return db.query(models.CommissionConfig).filter(
        models.CommissionConfig.category_id == category_id,
        models.CommissionConfig.client_id == None
    ).all()

def update_commission_config(db: Session, config: schemas.CommissionConfigCreate):
    # Unique check: client_id OR category_id + com_type_id
    db_config = db.query(models.CommissionConfig).filter(
        models.CommissionConfig.client_id == config.client_id,
        models.CommissionConfig.category_id == config.category_id,
        models.CommissionConfig.com_type_id == config.com_type_id
    ).first()

    if db_config:
        for key, value in config.dict().items():
            setattr(db_config, key, value)
    else:
        db_config = models.CommissionConfig(**config.dict())
        db.add(db_config)
    
    db.commit()
    db.refresh(db_config)
    return db_config
