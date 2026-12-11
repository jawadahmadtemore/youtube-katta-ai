"""Users, organisations, teams, roles and encrypted API credentials."""
import enum
from sqlalchemy import Boolean, Enum, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from ..db.base import Base, TimestampMixin

class Role(str, enum.Enum):
    OWNER="owner"; ADMIN="admin"; EDITOR="editor"; REVIEWER="reviewer"; VIEWER="viewer"

class Organization(Base, TimestampMixin):
    __tablename__="organizations"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    name: Mapped[str]=mapped_column(String(200), nullable=False)
    slug: Mapped[str]=mapped_column(String(200), unique=True, index=True, nullable=False)
    plan: Mapped[str]=mapped_column(String(50), default="free")
    users=relationship("User", back_populates="organization")
    projects=relationship("Project", back_populates="organization")

class User(Base, TimestampMixin):
    __tablename__="users"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    email: Mapped[str]=mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str]=mapped_column(String(255), nullable=False)
    full_name: Mapped[str]=mapped_column(String(200), default="")
    role: Mapped[Role]=mapped_column(Enum(Role), default=Role.EDITOR, nullable=False)
    is_active: Mapped[bool]=mapped_column(Boolean, default=True)
    organization_id: Mapped[int | None]=mapped_column(ForeignKey("organizations.id"), nullable=True)
    organization=relationship("Organization", back_populates="users")
    projects=relationship("Project", back_populates="owner")
    __table_args__=(Index("ix_users_org_role", "organization_id", "role"),)

class Team(Base, TimestampMixin):
    __tablename__="teams"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    name: Mapped[str]=mapped_column(String(200), nullable=False)
    organization_id: Mapped[int]=mapped_column(ForeignKey("organizations.id"), nullable=False, index=True)
    members=relationship("TeamMembership", back_populates="team")

class TeamMembership(Base, TimestampMixin):
    __tablename__="team_memberships"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    team_id: Mapped[int]=mapped_column(ForeignKey("teams.id"), nullable=False)
    user_id: Mapped[int]=mapped_column(ForeignKey("users.id"), nullable=False)
    role: Mapped[Role]=mapped_column(Enum(Role), default=Role.EDITOR)
    team=relationship("Team", back_populates="members")

class ApiCredential(Base, TimestampMixin):
    """Encrypted third-party credential (value stored Fernet-encrypted, never plaintext)."""
    __tablename__="api_credentials"
    id: Mapped[int]=mapped_column(Integer, primary_key=True)
    organization_id: Mapped[int]=mapped_column(ForeignKey("organizations.id"), nullable=False, index=True)
    provider: Mapped[str]=mapped_column(String(100), nullable=False, index=True)
    label: Mapped[str]=mapped_column(String(200), default="")
    encrypted_value: Mapped[str]=mapped_column(Text, nullable=False)
    is_active: Mapped[bool]=mapped_column(Boolean, default=True)
