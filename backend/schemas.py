from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

OrderStatus = Literal["draft", "sent", "received", "cancelled"]
OrderOrigin = Literal["refill", "manual", "customer", "import"]
InvoiceStatus = Literal["paid", "unpaid", "overdue", "refunded"]
InvoiceDocType = Literal["purchase", "sale", "return"]
PaymentMethod = Literal["card", "cash", "blik", "transfer"]
ReceiptFormat = Literal["paper", "e_paragon"]
KsefEnv = Literal["test", "demo", "prod"]
ImportKind = Literal["catalog", "pos_sales", "jpk_mag", "ksef_fa3"]


ShopKind = Literal["grocery_small", "home_medium", "retail", "custom"]


def _iso_date(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    return date.fromisoformat(str(value)[:10]).isoformat()


class ShopCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    kind: ShopKind = "retail"
    description: str = Field(default="", max_length=1000)
    nip: str = Field(default="", max_length=32)
    ksef_env: KsefEnv = "test"
    switch_to: bool = True

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Nazwa sklepu nie może być pusta")
        return value


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    icon_key: str | None = Field(default=None, max_length=40)
    shop_id: int | None = None

    @field_validator("name")
    @classmethod
    def strip_cat_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Nazwa kategorii nie może być pusta")
        return value


class ShopSwitch(BaseModel):
    shop_id: int


class ShopScope(BaseModel):
    shop_ids: list[int] = Field(min_length=1)


class LoadSample(BaseModel):
    sample_key: Literal["grocery_small", "home_medium"]


class ProductSupplierIn(BaseModel):
    supplier_id: int
    sales_rep_id: int | None = None
    purchase_price: float | None = Field(default=None, ge=0)
    lead_time_days: int | None = Field(default=None, ge=0, le=365)
    is_primary: bool = False


class ProductCreate(BaseModel):
    shop_id: int | None = None
    sku: str = Field(min_length=1, max_length=64)
    ean: str | None = Field(default=None, max_length=32)
    plu: str | None = Field(default=None, max_length=32)
    name: str = Field(min_length=1, max_length=200)
    brand: str = Field(default="", max_length=100)
    manufacturer: str = Field(default="", max_length=120)
    variant_size: str = Field(default="", max_length=40)
    pack_size: int = Field(default=1, ge=1, le=10000)
    category: str = Field(default="Bez kategorii", max_length=100)
    subcategory: str = Field(default="", max_length=100)
    unit: str = Field(default="szt", max_length=16)
    purchase_price: float = Field(default=0, ge=0)
    sell_price: float = Field(default=0, ge=0)
    vat_rate: float = Field(default=23, ge=0, le=100)
    ptu_letter: str | None = Field(default=None, max_length=4)
    stock_qty: float = Field(default=0, ge=0)
    min_stock: float = Field(default=0, ge=0)
    shelf_life_days: int | None = Field(default=None, ge=1, le=3650)
    supplier_id: int | None = None
    sales_rep_id: int | None = None
    suppliers: list[ProductSupplierIn] | None = None

    @field_validator("sku", "name", "category", "unit")
    @classmethod
    def strip_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Pole nie może być puste")
        return value


class ProductUpdate(BaseModel):
    sku: str | None = Field(default=None, min_length=1, max_length=64)
    ean: str | None = Field(default=None, max_length=32)
    plu: str | None = Field(default=None, max_length=32)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    brand: str | None = Field(default=None, max_length=100)
    manufacturer: str | None = Field(default=None, max_length=120)
    variant_size: str | None = Field(default=None, max_length=40)
    pack_size: int | None = Field(default=None, ge=1, le=10000)
    category: str | None = Field(default=None, min_length=1, max_length=100)
    subcategory: str | None = Field(default=None, max_length=100)
    unit: str | None = Field(default=None, min_length=1, max_length=16)
    purchase_price: float | None = Field(default=None, ge=0)
    sell_price: float | None = Field(default=None, ge=0)
    vat_rate: float | None = Field(default=None, ge=0, le=100)
    ptu_letter: str | None = Field(default=None, max_length=4)
    stock_qty: float | None = Field(default=None, ge=0)
    min_stock: float | None = Field(default=None, ge=0)
    shelf_life_days: int | None = Field(default=None, ge=1, le=3650)
    supplier_id: int | None = None
    sales_rep_id: int | None = None
    active: bool | None = None
    suppliers: list[ProductSupplierIn] | None = None


class StockPatch(BaseModel):
    delta: float | None = None
    set_qty: float | None = Field(default=None, ge=0)
    reason: str | None = Field(default=None, max_length=200)


class AutoCategorizeRequest(BaseModel):
    dry_run: bool = False
    only_uncategorized: bool = True


class BulkCategoryRequest(BaseModel):
    product_ids: list[int] = Field(min_length=1)
    category: str = Field(min_length=1, max_length=100)
    subcategory: str = Field(default="", max_length=100)


class SupplierCreate(BaseModel):
    shop_id: int | None = None
    name: str = Field(min_length=1, max_length=200)
    nip: str = Field(default="", max_length=32)
    email: str = Field(default="", max_length=200)
    phone: str = Field(default="", max_length=50)
    lead_time_days: int = Field(default=3, ge=0, le=365)
    delivery_days: str = Field(default="", max_length=64)
    cutoff_hour: str = Field(default="", max_length=16)
    min_order_pln: float = Field(default=0, ge=0)
    payment_terms_days: int = Field(default=14, ge=0, le=365)
    notes: str = Field(default="", max_length=1000)
    bank_account: str = Field(default="", max_length=64)
    vat_status: str = Field(default="", max_length=64)
    vat_checked_at: str = Field(default="", max_length=64)
    vat_request_id: str = Field(default="", max_length=128)
    address: str = Field(default="", max_length=400)


class SupplierUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    nip: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=200)
    phone: str | None = Field(default=None, max_length=50)
    lead_time_days: int | None = Field(default=None, ge=0, le=365)
    delivery_days: str | None = Field(default=None, max_length=64)
    cutoff_hour: str | None = Field(default=None, max_length=16)
    min_order_pln: float | None = Field(default=None, ge=0)
    payment_terms_days: int | None = Field(default=None, ge=0, le=365)
    notes: str | None = Field(default=None, max_length=1000)
    bank_account: str | None = Field(default=None, max_length=64)
    vat_status: str | None = Field(default=None, max_length=64)
    vat_checked_at: str | None = Field(default=None, max_length=64)
    vat_request_id: str | None = Field(default=None, max_length=128)
    address: str | None = Field(default=None, max_length=400)


class SalesRepCreate(BaseModel):
    shop_id: int | None = None
    supplier_id: int
    full_name: str = Field(min_length=1, max_length=160)
    brand_scope: str = Field(default="", max_length=200)
    phone: str = Field(default="", max_length=50)
    email: str = Field(default="", max_length=200)
    visit_day: str = Field(default="", max_length=64)
    notes: str = Field(default="", max_length=1000)


class RegisterCreate(BaseModel):
    shop_id: int | None = None
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=120)
    model: str = Field(default="", max_length=120)
    protocol: str = Field(default="PC-POS", max_length=64)
    connection_type: Literal["lan_tcp", "serial_com", "folder_watch", "webhook"] = "lan_tcp"
    endpoint: str = Field(default="", max_length=200)
    watch_folder: str = Field(default="", max_length=400)
    baud_rate: int = Field(default=9600, ge=1200, le=921600)


class RegisterUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    model: str | None = Field(default=None, max_length=120)
    protocol: str | None = Field(default=None, max_length=64)
    connection_type: Literal["lan_tcp", "serial_com", "folder_watch", "webhook"] | None = None
    endpoint: str | None = Field(default=None, max_length=200)
    watch_folder: str | None = Field(default=None, max_length=400)
    baud_rate: int | None = Field(default=None, ge=1200, le=921600)
    status: Literal["online", "offline", "syncing"] | None = None
    regenerate_token: bool = False


class PosWebhookItemIn(BaseModel):
    product_id: int | None = None
    ean: str = Field(default="", max_length=32)
    sku: str = Field(default="", max_length=64)
    plu: str = Field(default="", max_length=32)
    name: str = Field(default="", max_length=200)
    qty: float = Field(gt=0)
    unit_price: float | None = Field(default=None, ge=0)


class PosWebhookReceiptIn(BaseModel):
    receipt_number: str = Field(default="", max_length=64)
    payment_method: PaymentMethod = "card"
    cashier_name: str = Field(default="", max_length=120)
    sold_at: str | None = None
    receipt_format: ReceiptFormat = "paper"
    eparagon_kid: str = Field(default="", max_length=120)
    fiscal_number: str = Field(default="", max_length=64)
    items: list[PosWebhookItemIn] = Field(min_length=1)

    @field_validator("sold_at")
    @classmethod
    def valid_webhook_stamp(cls, value: str | None) -> str | None:
        if not value or not str(value).strip():
            return None
        return datetime.fromisoformat(str(value).strip().replace("Z", "+00:00")).replace(tzinfo=None).isoformat(timespec="seconds")


class ReceiptItemIn(BaseModel):
    product_id: int
    qty: float = Field(gt=0)
    unit_cost: float | None = Field(default=None, ge=0)


class ReceiptCreate(BaseModel):
    shop_id: int | None = None
    supplier_id: int | None = None
    doc_number: str | None = Field(default=None, max_length=64)
    notes: str = Field(default="", max_length=1000)
    items: list[ReceiptItemIn] = Field(min_length=1)


class OrderItemIn(BaseModel):
    product_id: int
    qty: float = Field(gt=0)
    unit_price: float | None = Field(default=None, ge=0)


class OrderCreate(BaseModel):
    shop_id: int | None = None
    order_type: Literal["supplier", "customer"]
    origin: OrderOrigin | None = None
    supplier_id: int | None = None
    sales_rep_id: int | None = None
    counterparty_name: str = Field(default="", max_length=200)
    expected_date: str | None = None
    notes: str = Field(default="", max_length=1000)
    status: Literal["draft", "sent"] = "draft"
    items: list[OrderItemIn] = Field(min_length=1)

    @field_validator("expected_date")
    @classmethod
    def valid_date(cls, value: str | None) -> str | None:
        return _iso_date(value)


class OrderStatusPatch(BaseModel):
    status: OrderStatus
    received_items: list[ReceiptItemIn] | None = None


class OrderUpdate(BaseModel):
    supplier_id: int | None = None
    sales_rep_id: int | None = None
    counterparty_name: str | None = Field(default=None, max_length=200)
    expected_date: str | None = None
    notes: str | None = Field(default=None, max_length=1000)
    status: Literal["draft", "sent"] | None = None
    items: list[OrderItemIn] = Field(min_length=1)

    @field_validator("expected_date")
    @classmethod
    def valid_update_date(cls, value: str | None) -> str | None:
        return _iso_date(value)


class RefillOrderCreate(BaseModel):
    shop_id: int | None = None
    supplier_id: int
    sales_rep_id: int | None = None
    expected_date: str | None = None
    notes: str | None = Field(default=None, max_length=1000)
    items: list[OrderItemIn] | None = None
    status: Literal["draft", "sent"] = "draft"

    @field_validator("expected_date")
    @classmethod
    def valid_refill_date(cls, value: str | None) -> str | None:
        return _iso_date(value)


class SaleItemIn(BaseModel):
    product_id: int
    qty: float = Field(gt=0)
    unit_price: float | None = Field(default=None, ge=0)


class SaleCreate(BaseModel):
    shop_id: int | None = None
    payment_method: PaymentMethod = "card"
    register_id: int | None = None
    cashier_name: str = Field(default="", max_length=120)
    sold_at: str | None = None
    receipt_format: ReceiptFormat = "paper"
    eparagon_kid: str = Field(default="", max_length=120)
    fiscal_number: str = Field(default="", max_length=64)
    items: list[SaleItemIn] = Field(min_length=1)

    @field_validator("sold_at")
    @classmethod
    def valid_stamp(cls, value: str | None) -> str | None:
        if not value:
            return None
        return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None).isoformat(timespec="seconds")


class InvoiceItemIn(BaseModel):
    product_id: int | None = None
    raw_name: str = Field(default="", max_length=200)
    ean: str = Field(default="", max_length=32)
    qty: float = Field(gt=0)
    unit: str = Field(default="szt", max_length=16)
    unit_price_net: float | None = Field(default=None, ge=0)
    vat_rate: float | None = Field(default=None, ge=0, le=100)


class InvoiceCreate(BaseModel):
    shop_id: int | None = None
    doc_type: InvoiceDocType
    counterparty: str = Field(min_length=1, max_length=200)
    counterparty_nip: str = Field(default="", max_length=32)
    ksef_number: str = Field(default="", max_length=64)
    supplier_id: int | None = None
    issue_date: str | None = None
    sale_date: str | None = None
    due_date: str | None = None
    payment_method: str = Field(default="transfer", max_length=32)
    bank_account: str = Field(default="", max_length=64)
    total_net: float | None = Field(default=None, ge=0)
    vat_rate: float = Field(default=23, ge=0, le=100)
    status: InvoiceStatus | None = None
    notes: str = Field(default="", max_length=1000)
    items: list[InvoiceItemIn] | None = None
    auto_create_receipt: bool = False

    @field_validator("issue_date", "sale_date", "due_date")
    @classmethod
    def valid_date(cls, value: str | None) -> str | None:
        return _iso_date(value)


class InvoicePatch(BaseModel):
    status: InvoiceStatus | None = None
    accounting_exported: bool | None = None


class InvoiceReceivePzBody(BaseModel):
    items: list[ReceiptItemIn] | None = None


class ImportPreviewText(BaseModel):
    raw_text: str = Field(min_length=1)
    filename: str = "import.csv"
    delimiter: str | None = None


class ImportCommit(BaseModel):
    shop_id: int | None = None
    raw_text: str = Field(min_length=1)
    filename: str = "import.csv"
    import_kind: ImportKind | None = None
    mapping: dict[str, str] | None = None
    delimiter: str | None = None
    encoding: str | None = None
    shop_name: str | None = Field(default=None, max_length=200)
    mode: Literal["merge", "new_shop"] = "merge"
    register_id: int | None = None
    save_profile_name: str | None = Field(default=None, max_length=100)
    row_overrides: dict[str, dict] = Field(default_factory=dict)
    auto_generate_sku: bool = True


class SampleKey(BaseModel):
    key: str


LlmProviderChoice = Literal["none", "auto", "gemini", "anthropic", "openai", "custom"]
LlmKeyProvider = Literal["gemini", "anthropic", "openai", "custom", "ksef"]


class SettingsUpdate(BaseModel):
    llm_provider: LlmProviderChoice | None = None
    gemini_api_key: str | None = Field(default=None, max_length=512)
    gemini_model: str | None = Field(default=None, max_length=128)
    anthropic_api_key: str | None = Field(default=None, max_length=512)
    anthropic_model: str | None = Field(default=None, max_length=128)
    openai_api_key: str | None = Field(default=None, max_length=512)
    openai_model: str | None = Field(default=None, max_length=128)
    custom_llm_api_key: str | None = Field(default=None, max_length=512)
    custom_llm_base_url: str | None = Field(default=None, max_length=512)
    custom_llm_model: str | None = Field(default=None, max_length=128)
    quick_api_key: str | None = Field(default=None, max_length=512)
    quick_model: str | None = Field(default=None, max_length=128)
    quick_base_url: str | None = Field(default=None, max_length=512)
    ksef_env: KsefEnv | None = None
    ksef_nip: str | None = Field(default=None, max_length=32)
    ksef_token: str | None = Field(default=None, max_length=512)
    clear_keys: list[LlmKeyProvider] = Field(default_factory=list)


class KsefImportXmlBody(BaseModel):
    xml: str = Field(min_length=1)
    ksef_number: str = Field(default="", max_length=80)
    doc_type: InvoiceDocType = "purchase"
    shop_id: int | None = None


class KsefSyncBody(BaseModel):
    days: int = Field(default=30, ge=1, le=365)
    shop_id: int | None = None


class KsefSendBody(BaseModel):
    offline_mode: bool = False


class KsefTestBody(BaseModel):
    env: KsefEnv | None = None
    nip: str | None = Field(default=None, max_length=32)
    token: str | None = Field(default=None, max_length=512)


class InvoiceVerifyVatBody(BaseModel):
    force_refresh: bool = False


class TestLlmRequest(BaseModel):
    provider: LlmProviderChoice | None = None


class ScanSampleRequest(BaseModel):
    doc_kind: Literal["invoice", "receipt", "order"] = "invoice"
    shop_id: int | None = None


ApiKeyScope = Literal[
    "read:stock",
    "read:sales",
    "read:orders",
    "read:invoices",
    "read:suppliers",
    "write:pos",
]


class ApiKeyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    scopes: list[ApiKeyScope] = Field(min_length=1)
    shop_id: int | None = None


class ApiKeyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    scopes: list[ApiKeyScope] | None = Field(default=None, min_length=1)
    shop_id: int | None = None


class PosWebhookBatchIn(BaseModel):
    receipts: list[PosWebhookReceiptIn] = Field(min_length=1, max_length=500)
