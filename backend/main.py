from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
import models, schemas, crud
from database import SessionLocal, engine, get_db

# Create tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Banking Dynamics API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Category Endpoints ---
@app.get("/categories", response_model=List[schemas.Category])
def get_categories(db: Session = Depends(get_db)):
    return crud.get_categories(db)

@app.post("/categories", response_model=schemas.Category)
def create_category(cat: schemas.CategoryCreate, db: Session = Depends(get_db)):
    return crud.create_category(db, cat)

@app.put("/categories/{id}", response_model=schemas.Category)
def update_category(id: int, cat: schemas.CategoryUpdate, db: Session = Depends(get_db)):
    db_cat = crud.update_category(db, id, cat)
    if not db_cat: raise HTTPException(status_code=404)
    return db_cat

@app.delete("/categories/{id}")
def delete_category(id: int, db: Session = Depends(get_db)):
    crud.delete_category(db, id)
    return {"status": "deleted"}

# --- Commission Type Endpoints ---
@app.get("/com-types", response_model=List[schemas.ComType])
def get_com_types(db: Session = Depends(get_db)):
    return crud.get_com_types(db)

@app.post("/com-types", response_model=schemas.ComType)
def create_com_type(ct: schemas.ComTypeCreate, db: Session = Depends(get_db)):
    return crud.create_com_type(db, ct)

@app.put("/com-types/{id}", response_model=schemas.ComType)
def update_com_type(id: int, ct: schemas.ComTypeUpdate, db: Session = Depends(get_db)):
    db_ct = crud.update_com_type(db, id, ct)
    if not db_ct: raise HTTPException(status_code=404)
    return db_ct

@app.delete("/com-types/{id}")
def delete_com_type(id: int, db: Session = Depends(get_db)):
    crud.delete_com_type(db, id)
    return {"status": "deleted"}

# --- Operation Type Endpoints ---
@app.get("/operation-types", response_model=List[schemas.OperationType])
def get_operation_types(db: Session = Depends(get_db)):
    return crud.get_operation_types(db)

@app.post("/operation-types", response_model=schemas.OperationType)
def create_operation_type(op: schemas.OperationTypeCreate, db: Session = Depends(get_db)):
    return crud.create_operation_type(db, op)

@app.put("/operation-types/{id}", response_model=schemas.OperationType)
def update_operation_type(id: int, op: schemas.OperationTypeUpdate, db: Session = Depends(get_db)):
    db_op = crud.update_operation_type(db, id, op)
    if not db_op: raise HTTPException(status_code=404)
    return db_op

@app.delete("/operation-types/{id}")
def delete_operation_type(id: int, db: Session = Depends(get_db)):
    crud.delete_operation_type(db, id)
    return {"status": "deleted"}

# --- Client Endpoints ---
@app.get("/clients", response_model=List[schemas.Client])
def read_clients(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_clients(db, skip=skip, limit=limit)

@app.post("/clients", response_model=schemas.Client)
def create_client(client: schemas.ClientCreate, db: Session = Depends(get_db)):
    return crud.create_client(db=db, client=client)

@app.get("/clients/{client_id}", response_model=schemas.Client)
def read_client(client_id: int, db: Session = Depends(get_db)):
    db_client = crud.get_client(db, client_id=client_id)
    if db_client is None:
        raise HTTPException(status_code=404, detail="Client not found")
    return db_client

# --- Commission Config Endpoints ---
@app.post("/commissions/config", response_model=schemas.CommissionConfig)
def update_commission_config(config: schemas.CommissionConfigCreate, db: Session = Depends(get_db)):
    return crud.update_commission_config(db, config)

@app.get("/clients/{client_id}/effective/{com_type_id}", response_model=schemas.CommissionConfig)
def get_effective_commission(client_id: int, com_type_id: int, db: Session = Depends(get_db)):
    config, _ = crud.get_effective_commission(db, client_id, com_type_id)
    if not config:
        raise HTTPException(status_code=404, detail="No config found")
    return config

# --- Calculation ---
@app.post("/calculate", response_model=schemas.FeeCalculationResponse)
def calculate_fees(request: schemas.FeeCalculationRequest, db: Session = Depends(get_db)):
    res = crud.calculate_operation_fees(
        db, 
        request.client_id, 
        request.operation_code, 
        request.amount, 
        request.exchange_rate
    )
    if not res:
        raise HTTPException(status_code=404, detail="Calculation parameters not found")
    return res

# --- Seed Route ---
@app.get("/commissions/category/{category_id}", response_model=List[schemas.CommissionConfig])
def get_category_commissions(category_id: int, db: Session = Depends(get_db)):
    return crud.get_category_commissions(db, category_id)

@app.post("/seed")
def seed_data(db: Session = Depends(get_db)):
    # 1. Categories
    cats_data = [
        {"name": "Particulier", "code": "PARTICULIER"},
        {"name": "Corporate", "code": "CORPORATE"},
        {"name": "Institutionnel", "code": "INSTITUTIONNEL"}
    ]
    created_cats = []
    for c in cats_data:
        exists = db.query(models.Category).filter(models.Category.code == c["code"]).first()
        if not exists:
            db_cat = models.Category(**c)
            db.add(db_cat)
            db.commit()
            db.refresh(db_cat)
            created_cats.append(db_cat)
        else:
            created_cats.append(exists)

    # 2. Commission Types
    coms_data = [
        {"name": "Frais de Transfert", "code": "TRANSFER"},
        {"name": "Frais Swift", "code": "SWIFT"},
        {"name": "Commission de Change", "code": "EXCHANGE"},
        {"name": "Forfait FLAT", "code": "FLAT"}
    ]
    created_coms = {}
    for com in coms_data:
        exists = db.query(models.ComType).filter(models.ComType.code == com["code"]).first()
        if not exists:
            db_com = models.ComType(**com)
            db.add(db_com)
            db.commit()
            db.refresh(db_com)
            created_coms[com["code"]] = db_com
        else:
            created_coms[com["code"]] = exists

    # 3. Operation Types
    ops_data = [
        {"name": "Virement National", "code": "VIRE_NAT", "comms": ["TRANSFER"]},
        {"name": "Virement International", "code": "VIRE_INT", "comms": ["TRANSFER", "SWIFT", "EXCHANGE"]}
    ]
    for op in ops_data:
        exists = db.query(models.OperationType).filter(models.OperationType.code == op["code"]).first()
        if not exists:
            db_op = models.OperationType(name=op["name"], code=op["code"])
            db_op.commissions = [created_coms[cc] for cc in op["comms"]]
            db.add(db_op)
            db.commit()

    # 4. Standard Base Commissions (Defaults)
    for cat in created_cats:
        for code, com_obj in created_coms.items():
            exists = db.query(models.CommissionConfig).filter(
                models.CommissionConfig.category_id == cat.id,
                models.CommissionConfig.com_type_id == com_obj.id,
                models.CommissionConfig.client_id == None
            ).first()
            if not exists:
                db.add(models.CommissionConfig(
                    category_id=cat.id,
                    com_type_id=com_obj.id,
                    is_enabled=True if code != "FLAT" else False,
                    percentage_value=1.5 if cat.code == "PARTICULIER" else 0.5,
                    floor=5000,
                    ceiling=200000
                ))
    db.commit()
    return {"status": "Database Seeded"}
