from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from firebase_admin import db
from typing import Literal
import datetime

router = APIRouter(prefix="/orders", tags=["Orders"])

# Valid order statuses
OrderStatus = Literal["Pending", "Confirmed", "Shipped", "Delivered", "Cancelled"]


#  Schemas 

class CreateOrderRequest(BaseModel):
    user_id:    str   = Field(..., description="Firebase UID of the buyer")
    product_id: str   = Field(..., description="Firebase key of the product")
    quantity:   int   = Field(1, ge=1, le=100)


class UpdateStatusRequest(BaseModel):
    status: OrderStatus


#  Endpoints 

@router.post("/create", summary="Buyer places an order")
def create_order(data: CreateOrderRequest):
    """
    Creates a new order in Firebase Realtime Database.
    Validates that the product exists and has sufficient stock.
    """
    # Check product exists and has stock
    product_ref = db.reference("products").child(data.product_id)
    product = product_ref.get()

    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    if product.get("stock", 0) < data.quantity:
        raise HTTPException(
            status_code=400,
            detail=f"Insufficient stock. Available: {product.get('stock', 0)}"
        )

    # Reduce stock
    new_stock = product["stock"] - data.quantity
    product_ref.update({"stock": new_stock})

    # Create order
    try:
        ref = db.reference("orders").push({
            "user_id":    data.user_id,
            "product_id": data.product_id,
            "product":    product.get("name", "Unknown"),
            "quantity":   data.quantity,
            "price":      product.get("price", 0) * data.quantity,
            "status":     "Pending",
            "created_at": datetime.datetime.utcnow().isoformat(),
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    return {
        "message":  "Order placed successfully",
        "order_id": ref.key,
        "product":  product.get("name"),
        "quantity": data.quantity,
        "total":    product.get("price", 0) * data.quantity,
        "status":   "Pending",
    }


@router.get("/history/{user_id}", summary="Get all orders for a buyer")
def order_history(user_id: str):
    """Returns all orders belonging to the given user."""
    try:
        all_orders = db.reference("orders").get()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    if not all_orders:
        return []

    user_orders = [
        {"order_id": key, **value}
        for key, value in all_orders.items()
        if value.get("user_id") == user_id
    ]

    # Sort newest first
    user_orders.sort(key=lambda o: o.get("created_at", ""), reverse=True)
    return user_orders


@router.put("/{order_id}/status", summary="Seller updates order status")
def update_status(order_id: str, data: UpdateStatusRequest):
    """Updates the status of an order (Pending → Confirmed → Shipped → Delivered)."""
    ref = db.reference("orders").child(order_id)
    order = ref.get()

    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    ref.update({
        "status":     data.status,
        "updated_at": datetime.datetime.utcnow().isoformat(),
    })

    return {
        "message":  f"Order status updated to '{data.status}'",
        "order_id": order_id,
        "status":   data.status,
    }


@router.get("/all", summary="Get all orders (admin / debug)")
def get_all_orders():
    """Returns all orders in the system."""
    try:
        all_orders = db.reference("orders").get()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    if not all_orders:
        return []

    return [{"order_id": key, **value} for key, value in all_orders.items()]
