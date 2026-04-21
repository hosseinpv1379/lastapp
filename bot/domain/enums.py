"""تمام enum های دامنه در یک مکان."""

from __future__ import annotations

from enum import StrEnum


class UserRole(StrEnum):
    USER = "user"
    RESELLER = "reseller"
    ADMIN = "admin"
    SUPERADMIN = "superadmin"


class OrderStatus(StrEnum):
    PENDING = "pending"
    PAID = "paid"
    PROCESSING = "processing"
    ACTIVE = "active"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AccountStatus(StrEnum):
    ACTIVE = "active"
    EXPIRED = "expired"
    SUSPENDED = "suspended"
    DELETED = "deleted"


class PaymentMethod(StrEnum):
    WALLET = "wallet"
    CARD = "card"
    CRYPTO = "crypto"
    ADMIN = "admin"


class TransactionType(StrEnum):
    DEPOSIT = "deposit"
    PURCHASE = "purchase"
    REFUND = "refund"
    ADMIN_ADJUST = "admin_adjust"
    REFERRAL = "referral"


class InboundProtocol(StrEnum):
    VMESS = "vmess"
    VLESS = "vless"
    TROJAN = "trojan"
    SHADOWSOCKS = "shadowsocks"
