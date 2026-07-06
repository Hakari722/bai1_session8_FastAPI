from fastapi import FastAPI, HTTPException, Query, status
from typing import List, Optional
from models import (CarrierCreate, CarrierResponse, ShipmentCreate, ShipmentResponse, CarrierStatus)

app = FastAPI(title="Logistics Fleet Management API", version="1.0.0")

carriers_db = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments_db = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

carrier_id_counter = 4
shipment_id_counter = 2


@app.post("/carriers", response_model=CarrierResponse, status_code=status.HTTP_201_CREATED, tags=["Carriers"])
def create_carrier(carrier_in: CarrierCreate):
    global carrier_id_counter
    
    for c in carriers_db:
        if c["code"].upper() == carrier_in.code.upper():
            raise HTTPException(
                status_code=400, 
                detail=f"Carrier code '{carrier_in.code}' already exists."
            )
            
    new_carrier = {
        "id": carrier_id_counter,
        **carrier_in.dict()
    }
    carriers_db.append(new_carrier)
    carrier_id_counter += 1
    return new_carrier


@app.get("/carriers", response_model=List[CarrierResponse], tags=["Carriers"])
def get_carriers(
    keyword: Optional[str] = Query(None, description="Tìm theo code hoặc name (không phân biệt hoa/thường)"),
    status: Optional[CarrierStatus] = Query(None, description="Lọc chính xác theo trạng thái"),
    min_weight: Optional[int] = Query(None, description="Lọc tải trọng tối đa từ mức này trở lên", gt=0)
):
    filtered_carriers = carriers_db
    
    if keyword:
        kw = keyword.lower()
        filtered_carriers = [
            c for c in filtered_carriers 
            if kw in c["name"].lower() or kw in c["code"].lower()
        ]
        

    if status:
        filtered_carriers = [c for c in filtered_carriers if c["status"] == status]
        
    if min_weight is not None:
        filtered_carriers = [c for c in filtered_carriers if c["max_weight_capacity"] >= min_weight]
        
    return filtered_carriers


@app.get("/carriers/{carrier_id}", response_model=CarrierResponse, tags=["Carriers"])
def get_carrier_by_id(carrier_id: int):
    for c in carriers_db:
        if c["id"] == carrier_id:
            return c
    raise HTTPException(status_code=404, detail="Carrier not found")


@app.put("/carriers/{carrier_id}", response_model=CarrierResponse, tags=["Carriers"])
def update_carrier(carrier_id: int, carrier_in: CarrierCreate):
    for c in carriers_db:
        if c["id"] == carrier_id:
            for other in carriers_db:
                if other["id"] != carrier_id and other["code"].upper() == carrier_in.code.upper():
                    raise HTTPException(status_code=400, detail="Carrier code already exists in another record.")
            
            c.update(carrier_in.dict())
            return c
            
    raise HTTPException(status_code=404, detail="Carrier not found")


@app.delete("/carriers/{carrier_id}", tags=["Carriers"])
def delete_carrier(carrier_id: int):
    for index, c in enumerate(carriers_db):
        if c["id"] == carrier_id:
            carriers_db.pop(index)
            return {"message": f"Carrier with ID {carrier_id} deleted successfully."}
            
    raise HTTPException(status_code=404, detail="Carrier not found")



@app.post("/shipments", response_model=ShipmentResponse, status_code=status.HTTP_201_CREATED, tags=["Shipments"])
def create_shipment(shipment_in: ShipmentCreate):
    global shipment_id_counter
    
    target_carrier = None
    for c in carriers_db:
        if c["id"] == shipment_in.carrier_id:
            target_carrier = c
            break
            
    if not target_carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
        
    if target_carrier["status"] != "ACTIVE":
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot assign shipment. Carrier status is currently '{target_carrier['status']}'."
        )
        
    if shipment_in.total_weight > target_carrier["max_weight_capacity"]:
        raise HTTPException(
            status_code=400, 
            detail=(
                f"Overload Error! Shipment weight ({shipment_in.total_weight} kg) exceeds "
                f"carrier maximum capacity ({target_carrier['max_weight_capacity']} kg)."
            )
        )
        
    new_shipment = {
        "id": shipment_id_counter,
        **shipment_in.dict()
    }
    shipments_db.append(new_shipment)
    shipment_id_counter += 1
    return new_shipment

@app.get("/shipments", response_model=List[ShipmentResponse], tags=["Shipments"])
def get_shipments():
    return shipments_db