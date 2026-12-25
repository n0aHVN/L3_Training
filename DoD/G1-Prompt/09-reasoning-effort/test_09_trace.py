from g1.render import PROMPTS
from g1.score import parse_tagged, sla_credit


def test_trace_and_answer_are_split():
    got = parse_tagged('<result id="c1"><thinking>60 min, 10%</thinking><answer>80.00</answer></result>')
    assert got == {"c1": {"thinking": "60 min, 10%", "answer": "80.00"}}


def test_expected_credit_at_the_band_edges():
    assert sla_credit({"downtime": 432, "maintenance": 0, "fee": 100}) == 10
    assert sla_credit({"downtime": 433, "maintenance": 0, "fee": 100}) == 25
    assert sla_credit({"downtime": 2161, "maintenance": 0, "fee": 100}) == 100


def test_only_the_audited_route_asks_for_tagged_reasoning():
    using = {p.name for p in PROMPTS.glob("*.j2") if "thinking" in p.read_text(encoding="utf-8")}
    assert using == {"sla_credit.v1.j2"}
