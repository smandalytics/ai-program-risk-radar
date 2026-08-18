import io

from src.models.enums import RADAR_AXIS_LABELS, Confidence, Proximity, ResponseStrategy, RiskAxis, RiskStatus
from src.models.risk_register import RiskDescription, RiskRegisterItem
from src.ui_helpers import from_editor_rows, parse_register_csv, register_to_csv, to_editor_rows


class _FakeUploadedFile:
    """Minimal stand-in for Streamlit's UploadedFile - just needs .getvalue()."""

    def __init__(self, content: bytes):
        self._content = content

    def getvalue(self) -> bytes:
        return self._content


def _sample_items() -> list[RiskRegisterItem]:
    return [
        RiskRegisterItem(
            id="RISK-001",
            description=RiskDescription(cause="c1", event="e1", effect="f1"),
            axis=RiskAxis.BUDGET_COST,
            probability_pct=60,
            impact=4,
            proximity=Proximity.NEAR_TERM,
            triggers=["trigger a", "trigger b"],
            owner="PM",
            response_strategy=ResponseStrategy.MITIGATE,
            status=RiskStatus.OPEN,
            confidence=Confidence.HIGH,
        ),
        RiskRegisterItem(
            id="RISK-002",
            description=RiskDescription(cause="c2", event="e2", effect="f2"),
            axis=RiskAxis.TEAM_RESOURCING,
            probability_pct=30,
            impact=2,
            proximity=Proximity.LONG_TERM,
            triggers=[],
            owner="Eng Lead",
            response_strategy=ResponseStrategy.ACCEPT,
            status=RiskStatus.OPEN,
            confidence=Confidence.LOW,
        ),
    ]


def test_csv_export_import_roundtrip():
    original = _sample_items()
    rows = to_editor_rows(original)
    csv_text = register_to_csv(rows)

    uploaded = _FakeUploadedFile(csv_text.encode("utf-8"))
    parsed_rows = parse_register_csv(uploaded)
    reconstructed = from_editor_rows(parsed_rows)

    assert len(reconstructed) == len(original)
    for orig, recon in zip(original, reconstructed):
        assert recon.id == orig.id
        assert recon.description == orig.description
        assert recon.axis == orig.axis
        assert recon.probability_pct == orig.probability_pct
        assert recon.impact == orig.impact
        assert recon.proximity == orig.proximity
        assert recon.triggers == orig.triggers
        assert recon.owner == orig.owner
        assert recon.response_strategy == orig.response_strategy
        assert recon.status == orig.status
        # Confidence isn't part of the table/CSV shape (it's a derived AI
        # signal, not user-editable data) - reconstructed rows always fall
        # back to the model's default rather than round-tripping.
        assert recon.confidence == Confidence.LOW


def test_parse_register_csv_rejects_wrong_headers():
    bad_csv = "Name,Description\nfoo,bar\n"
    uploaded = _FakeUploadedFile(bad_csv.encode("utf-8"))
    try:
        parse_register_csv(uploaded)
        assert False, "expected ValueError"
    except ValueError as e:
        assert "Risk Axis" in str(e)


def test_parse_register_csv_handles_bom():
    rows = to_editor_rows(_sample_items())
    csv_text = register_to_csv(rows)
    bom_bytes = b"\xef\xbb\xbf" + csv_text.encode("utf-8")
    uploaded = _FakeUploadedFile(bom_bytes)

    parsed_rows = parse_register_csv(uploaded)
    assert len(parsed_rows) == 2
    assert parsed_rows[0]["Risk Axis"] == RADAR_AXIS_LABELS[RiskAxis.BUDGET_COST]


def test_to_editor_rows_uses_human_readable_axis_label():
    rows = to_editor_rows(_sample_items())
    assert rows[0]["Risk Axis"] == "Budget & Cost"


def test_from_editor_rows_accepts_raw_enum_value_for_backward_compatibility():
    # Older CSV exports (pre-label) stored the raw enum value ("budget_cost")
    # in the Risk Axis column - those must still import cleanly.
    row = {
        "ID": "RISK-001", "Risk Axis": "budget_cost", "Cause": "c", "Event": "e", "Effect": "f",
        "Probability %": 50, "Impact (1-5)": 3, "Proximity": "near_term",
        "Response Strategy": "mitigate", "Status": "open",
    }
    items = from_editor_rows([row])
    assert items[0].axis == RiskAxis.BUDGET_COST
