from pyme_analytics.abc import ABCAnalyzer
from pyme_analytics.basket import MarketBasketAnalyzer
from pyme_analytics.inventory import InventoryOptimizer
from pyme_analytics.models import TransactionRecord
from pyme_analytics.rfm import RFMAnalyzer


def _tx(ticket_id="T1", fecha="2026-03-01", cliente_id="C1", sku="SKU-1", cantidad=1.0, precio=100.0):
    return TransactionRecord(
        ticket_id=ticket_id,
        fecha=fecha,
        cliente_id=cliente_id,
        sku=sku,
        descripcion=f"Item {sku}",
        cantidad=cantidad,
        precio_unitario=precio,
        importe_total=cantidad * precio,
    )


def test_empty_inputs_return_empty_results():
    assert RFMAnalyzer.analyze_customers([]) == []
    assert ABCAnalyzer.classify_inventory([]) == []
    assert MarketBasketAnalyzer.find_rules([]) == []
    assert InventoryOptimizer.calculate_reorder_points([], {}) == []


def test_rfm_respects_reference_date_and_clamps_negative_recency():
    txs = [_tx(fecha="2026-03-10", cliente_id="C1")]
    same_day = RFMAnalyzer.analyze_customers(txs, reference_date="2026-03-05")
    assert len(same_day) == 1
    assert same_day[0].recency_days == 0
    assert same_day[0].frequency_count == 1
    assert same_day[0].monetary_total == 100.0

    older = RFMAnalyzer.analyze_customers(txs, reference_date="2026-03-20")
    assert older[0].recency_days == 10


def test_abc_returns_empty_on_zero_revenue_and_classifies_thresholds():
    assert ABCAnalyzer.classify_inventory([_tx(precio=0.0)]) == []

    txs = [
        _tx(sku="S1", cantidad=1, precio=70.0),
        _tx(sku="S2", cantidad=1, precio=20.0),
        _tx(sku="S3", cantidad=1, precio=10.0),
    ]
    items = ABCAnalyzer.classify_inventory(txs)
    assert [(i.sku, i.categoria_abc) for i in items] == [("S1", "A"), ("S2", "B"), ("S3", "C")]

    dominant = [_tx(sku="TOP", cantidad=1, precio=90.0), _tx(sku="TAIL", cantidad=1, precio=10.0)]
    dom_items = ABCAnalyzer.classify_inventory(dominant)
    assert [(i.sku, i.categoria_abc) for i in dom_items] == [("TOP", "A"), ("TAIL", "C")]


def test_market_basket_single_item_baskets_produce_no_rules():
    txs = [
        _tx(ticket_id="T1", sku="SKU-A"),
        _tx(ticket_id="T2", sku="SKU-B"),
    ]
    assert MarketBasketAnalyzer.find_rules(txs, min_support=0.01, min_confidence=0.01) == []


def test_inventory_handles_zero_demand_and_missing_stock_entry():
    txs = [_tx(sku="ZERO", cantidad=0.0, precio=10.0), _tx(sku="MISSING", cantidad=2.0, precio=10.0)]
    results = {r["sku"]: r for r in InventoryOptimizer.calculate_reorder_points(txs, {"ZERO": 50.0})}
    assert results["ZERO"]["velocidad_diaria"] == 0.0
    assert results["ZERO"]["dias_inventario_doi"] == 999.0
    assert results["MISSING"]["stock_actual"] == 0.0
    assert results["MISSING"]["estado_alerta"] == "CRÍTICO (Riesgo de Desabasto)"


def test_inventory_velocity_uses_calendar_span_not_active_days():
    txs = [
        _tx(ticket_id="T1", fecha="2026-03-01", sku="SKU-X", cantidad=10.0),
        _tx(ticket_id="T2", fecha="2026-03-30", sku="SKU-X", cantidad=10.0),
    ]
    results = InventoryOptimizer.calculate_reorder_points(txs, {"SKU-X": 10.0})
    assert len(results) == 1
    assert results[0]["velocidad_diaria"] == round(20.0 / 30, 2)
