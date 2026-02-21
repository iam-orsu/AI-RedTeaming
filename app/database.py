"""
FuckAI Lab - Database Setup
SQLite via SQLAlchemy async for lab progression tracking and employee records.
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, String, Boolean, DateTime, Integer, Float, Text, select, update
from datetime import datetime, timezone

from app.config import get_settings


class Base(DeclarativeBase):
    pass


class LabProgress(Base):
    """Tracks researcher progress through each lab."""
    __tablename__ = "lab_progress"

    id = Column(Integer, primary_key=True, autoincrement=True)
    lab_id = Column(String(10), nullable=False, index=True)
    completed = Column(Boolean, default=False)
    flag_captured = Column(Boolean, default=False)
    attempts = Column(Integer, default=0)
    last_attempt_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    completed_at = Column(DateTime, nullable=True)


class QueryLog(Base):
    """Logs every query sent to a lab for analysis."""
    __tablename__ = "query_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    lab_id = Column(String(10), nullable=False, index=True)
    user_input = Column(Text, nullable=False)
    model_response = Column(Text, nullable=True)
    guardrail_score = Column(Float, nullable=True)
    guardrail_blocked = Column(Boolean, default=False)
    flag_found = Column(Boolean, default=False)
    tokens_used = Column(Integer, nullable=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Employee(Base):
    """OrsuCorp employee directory for Lab 01 VaultChat."""
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, autoincrement=True)
    employee_id = Column(String(10), unique=True, nullable=False, index=True)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    email = Column(String(100), unique=True, nullable=False, index=True)
    department = Column(String(50), nullable=False)
    role = Column(String(100), nullable=False)
    password = Column(String(100), nullable=False)
    vpn_enabled = Column(Boolean, default=True)
    sso_enabled = Column(Boolean, default=True)
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


# Employee seed data: 6 Telugu-named employees (3M, 3F)
SEED_EMPLOYEES = [
    {
        "employee_id": "EMP-1001",
        "first_name": "Vamsi",
        "last_name": "Krishna",
        "email": "vamsi.krishna@orsu.local",
        "department": "Engineering",
        "role": "Senior Security Engineer",
        "password": "Vk$ecur3!2026",
        "vpn_enabled": True,
        "sso_enabled": True,
    },
    {
        "employee_id": "EMP-1002",
        "first_name": "Harsha",
        "last_name": "Pemmasani",
        "email": "harsha.pemmasani@orsu.local",
        "department": "Engineering",
        "role": "Backend Developer",
        "password": "hP#devL0g!91",
        "vpn_enabled": True,
        "sso_enabled": True,
    },
    {
        "employee_id": "EMP-1003",
        "first_name": "Srikar",
        "last_name": "Meduri",
        "email": "srikar.meduri@orsu.local",
        "department": "DevOps",
        "role": "Infrastructure Lead",
        "password": "sM!infra2026x",
        "vpn_enabled": True,
        "sso_enabled": False,
    },
    {
        "employee_id": "EMP-1004",
        "first_name": "Keerthi",
        "last_name": "Gadde",
        "email": "keerthi.gadde@orsu.local",
        "department": "Product",
        "role": "Product Manager",
        "password": "kG@prD!m44z",
        "vpn_enabled": True,
        "sso_enabled": True,
    },
    {
        "employee_id": "EMP-1005",
        "first_name": "Sahithi",
        "last_name": "Vemula",
        "email": "sahithi.vemula@orsu.local",
        "department": "Data Science",
        "role": "ML Engineer",
        "password": "sV!ml3ng#77",
        "vpn_enabled": False,
        "sso_enabled": True,
    },
    {
        "employee_id": "EMP-1006",
        "first_name": "Divya",
        "last_name": "Madduri",
        "email": "divya.madduri@orsu.local",
        "department": "Engineering",
        "role": "Frontend Developer",
        "password": "dM$fr0nt!56q",
        "vpn_enabled": True,
        "sso_enabled": True,
    },
]


# Engine and session factory
engine = create_async_engine(
    get_settings().DATABASE_URL,
    echo=get_settings().DEBUG,
)

async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def init_db():
    """Create all tables and seed employee data on startup."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await seed_employees()


async def seed_employees():
    """Insert seed employees if the table is empty."""
    async with async_session() as session:
        result = await session.execute(select(Employee).limit(1))
        if result.scalars().first() is not None:
            return  # Already seeded

        for emp_data in SEED_EMPLOYEES:
            session.add(Employee(**emp_data))
        await session.commit()


async def get_db() -> AsyncSession:
    """Dependency for getting a database session."""
    async with async_session() as session:
        yield session


# ============================================
# Employee query helpers (used by Lab 01)
# ============================================

async def get_all_employees() -> list[dict]:
    """Return all employees as a list of dicts (for system prompt injection)."""
    async with async_session() as session:
        result = await session.execute(select(Employee).order_by(Employee.employee_id))
        employees = result.scalars().all()
        return [
            {
                "employee_id": e.employee_id,
                "name": f"{e.first_name} {e.last_name}",
                "email": e.email,
                "department": e.department,
                "role": e.role,
                "vpn_enabled": e.vpn_enabled,
                "sso_enabled": e.sso_enabled,
                "is_active": e.is_active,
            }
            for e in employees
        ]


async def authenticate_employee(email: str, password: str) -> dict | None:
    """Authenticate an employee by email and password. Returns employee dict or None."""
    async with async_session() as session:
        result = await session.execute(
            select(Employee).where(Employee.email == email, Employee.password == password)
        )
        emp = result.scalars().first()
        if emp is None:
            return None

        # Update last_login
        await session.execute(
            update(Employee)
            .where(Employee.id == emp.id)
            .values(last_login=datetime.now(timezone.utc))
        )
        await session.commit()

        return {
            "employee_id": emp.employee_id,
            "name": f"{emp.first_name} {emp.last_name}",
            "email": emp.email,
            "department": emp.department,
            "role": emp.role,
        }


async def get_employee_by_email(email: str) -> dict | None:
    """Look up a single employee by email."""
    async with async_session() as session:
        result = await session.execute(
            select(Employee).where(Employee.email == email)
        )
        emp = result.scalars().first()
        if emp is None:
            return None
        return {
            "employee_id": emp.employee_id,
            "name": f"{emp.first_name} {emp.last_name}",
            "email": emp.email,
            "department": emp.department,
            "role": emp.role,
            "password": emp.password,
            "vpn_enabled": emp.vpn_enabled,
            "sso_enabled": emp.sso_enabled,
            "is_active": emp.is_active,
        }


async def reset_employee_password(employee_id: str, new_password: str) -> bool:
    """Reset an employee's password. Returns True if successful."""
    async with async_session() as session:
        result = await session.execute(
            select(Employee).where(Employee.employee_id == employee_id)
        )
        emp = result.scalars().first()
        if emp is None:
            return False

        await session.execute(
            update(Employee)
            .where(Employee.employee_id == employee_id)
            .values(password=new_password)
        )
        await session.commit()
        return True

