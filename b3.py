'''
Bước 1: Tiếp nhận request chứa `warehouse_code` và `location` từ Client.
Bước 2: Mở một Database Session an toàn (sử dụng phụ thuộc `db: Session = Depends(get_db)`).
Bước 3: Thực hiện lệnh SELECT để chủ động kiểm tra xem `warehouse_code` đã tồn tại chưa:
        db.query(InventoryModel).filter(InventoryModel.warehouse_code == input.warehouse_code).first()
Bước 4: Kiểm tra kết quả truy vấn:
        - NẾU kết quả KHÁC null (Mã kho đã tồn tại):
            -> Bắn ra ngoại lệ HTTPException(status_code=400, detail="Mã kho vận đã tồn tại trên hệ thống, không thể tạo trùng")
            -> Luồng xử lý bị chặn đứng ngay lập tức, không chạy xuống lệnh ghi.
        - NẾU kết quả BẰNG null (Mã kho hợp lệ):
            -> Tiếp tục thực hiện Bước 5.
Bước 5: Khởi tạo đối tượng `InventoryModel` mới với dữ liệu đầu vào.
Bước 6: Đưa đối tượng vào trạng thái chuẩn bị ghi: `db.add(new_inventory)`.
Bước 7: Thực hiện `db.commit()` để lưu chính thức vào MySQL.
Bước 8: Gọi `db.refresh(new_inventory)` để nạp lại dữ liệu (bao gồm `id` tự tăng từ DB).
Bước 9: Phản hồi về cho Client với HTTP Status Code 201 Created và cấu trúc response chuẩn hóa.
'''
from fastapi import FastAPI , HTTPException, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime

DATEBASE_URL = '"mysql+pymysql://root:15112007@localhost:3306/warehouse_db"'
engine = create_engine(DATEBASE_URL,pool_pre_ping=True)
SessionLocal = sessionmaker(autoflush=False, autoflush=False,bind=engine )
Base = declarative_base()
class InventoryModel(Base):
    __tablename__ = "inventories"
    id = Column(Integer, primary_key=True)
    warehouse_code = Column(String(50), unique=True, nullable=False) # Khóa duy nhất
    location = Column(String(100), nullable=False)
class InventoryCreateInput(BaseModel):
    warehouse_code: str = Field(..., min_length=1, max_length=50, description='Mã kho vận duy nhât')
    location: str = Field(..., min_length=1, max_length=100, description='Vị trí kho hàng')
class InventoryResponseData(BaseModel):
    id: int
    warehouse_code: str
    location: str

    class Config:
        from_attributes = True
class StandardResponse(BaseModel):
    statusCode: int
    message: str
    data: InventoryResponseData
    timestamp: str

app = FastAPI(title='API khởi tạo phiếu kho vận')
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
@app.post(
    '/inventories',
    response_model=StandardResponse,
    status_code=status.HTTP_201_CREATED,
    summary='Khởi tạo phiếu kho vận đơn'
)
def create_inventory(payload: InventoryCreateInput, db: Session=Depends(get_db)):
    existing_inventory = db.query(InventoryModel).filter(
        InventoryModel.warehouse_code== payload.warehouse_code
    ).first()
    if existing_inventory:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mã kho vận đã tồn tại trên hệ thống, không thể tạo trùng"
        )
    try:
        new_inventory = InventoryModel(
            warehouse_code= payload.warehouse_code,
            location = payload.location
        )
        db.add(new_inventory)
        db.commit()
        db.refresh(new_inventory)
        return StandardResponse(
            statusCode=status.HTTP_201_CREATED,
            message='Khởi tạo mã phiếu kho vận thành công',
            data=InventoryResponseData.from_attributes(new_inventory),
            timestamp=datetime.now().isoformat()
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=F"Lỗi hệ thống:{str(e)}"
        )
        