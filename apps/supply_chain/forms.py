"""Bootstrap 5 forms and inline formsets for Supply Chain & Materials."""
from django import forms
from django.forms import inlineformset_factory

from apps.accounts.forms import BootstrapFormMixin

from .models import InventoryRecord, Material, PurchaseOrder, PurchaseOrderItem, Supplier


class SupplierForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Supplier
        fields = [
            "code",
            "name",
            "contact_person",
            "email",
            "phone",
            "country",
            "rating",
            "on_time_delivery_pct",
            "lead_time_days",
            "status",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class MaterialForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Material
        fields = [
            "sku",
            "name",
            "category",
            "unit_of_measure",
            "unit_cost",
            "reorder_level",
            "preferred_supplier",
            "description",
            "is_active",
        ]
        widgets = {"description": forms.Textarea(attrs={"rows": 2})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class InventoryRecordForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = InventoryRecord
        fields = ["material", "plant", "quantity_on_hand", "reserved_qty", "warehouse_bin"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class PurchaseOrderForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = PurchaseOrder
        fields = [
            "po_number",
            "supplier",
            "destination_plant",
            "order_date",
            "expected_delivery_date",
            "status",
            "notes",
        ]
        widgets = {
            "order_date": forms.DateInput(attrs={"type": "date"}),
            "expected_delivery_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


class PurchaseOrderItemForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = PurchaseOrderItem
        fields = ["material", "quantity_ordered", "unit_price"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap()


PurchaseOrderItemFormSet = inlineformset_factory(
    PurchaseOrder,
    PurchaseOrderItem,
    form=PurchaseOrderItemForm,
    extra=2,
    can_delete=True,
)
