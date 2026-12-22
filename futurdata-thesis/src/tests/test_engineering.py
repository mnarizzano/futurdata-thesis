from copy import deepcopy
import pytest
from src.main.domain import CostEntry, Quantity, Status, MassLoss, Process, AnalysisParameters, EnergyRange, EmissionFactor, Timing, Instruction
from src.main.domain.values import convert
from src.main.examples.engineering_examples import q, synthetic_tree, source_cable_tree
from src.main.services.engineering import artifact_balance, analyze_process, analyze_pathway, normalized_initial, environmental_analysis, compare_pathways
from src.main.services.engineering.core import measured
from src.main.services.engineering.process import process_cost, processing_time, process_energy
from src.main.services.engineering.balances import process_losses
from src.main.services.tree_validation import validate_tree

@pytest.mark.parametrize("value,source,target,expected",[
    (1000,"mg","g",1),(1,"kg","g",1000),(1,"t","kg",1000),(1,"h","s",3600),
    (1,"g/s","kg/h",3.6),(1,"MJ","kWh",1/3.6),(1,"kW","W",1000),
    (1,"kWh/kg","kWh/t",1000),(1,"EUR/t","EUR/kg",.001),(1,"kg CO2e","g CO2e",1000),
    (1,"kg CO2e/kg","kg CO2e/t",1000)])
def test_units(value,source,target,expected):
    assert convert(value,source,target)==pytest.approx(expected)

@pytest.mark.parametrize("source,target",[("kg","s"),("EUR","EUR/h"),("kWh","kg"),("kg CO2e","kg")])
def test_bad_units(source,target):
    with pytest.raises(ValueError): convert(1,source,target)

def test_material_balance_complete_missing_zero_uncertainty():
    a=synthetic_tree().node("root")
    before=deepcopy(a)
    r=artifact_balance(a)
    assert r.balance.status=="Balanced"
    assert r.identified.value==1000
    assert a==before
    a.materials[0].mass=Quantity()
    r=artifact_balance(a)
    assert r.balance.status=="Insufficient information"
    assert r.identified.value==730 and not r.identified.complete
    assert all(not value.complete for _,value in r.balance.percentages)
    a.materials[0].mass=q(269)
    a.mass.uncertainty=2
    for m in a.materials: m.mass.uncertainty=0
    a.unidentified_material_mass.uncertainty=0
    assert artifact_balance(a).balance.status=="Within documented uncertainty"
    a.mass.uncertainty=0
    assert artifact_balance(a).balance.status=="Mass discrepancy"

def test_process_balance_independent_or_and_loss_reference():
    t=synthetic_tree(); p=t.node("manual")
    r=analyze_process(p,t.node("root"),[t.node("manual-sheath"),t.node("manual-inner")])
    assert r.balance.status=="Balanced"
    p.mass_losses=[MassLoss(name="output waste already accounted",output_artifact_id="manual-sheath",mass=q(420))]
    assert process_losses(p,{"manual-sheath","manual-inner"}).value==0
    p.mass_losses=None
    assert not analyze_process(p,t.node("root"),[t.node("manual-sheath"),t.node("manual-inner")]).balance.discrepancy.complete

def test_time_cost_energy_nested_actual_input_no_mutation():
    t=synthetic_tree(); before=t.to_dict()
    r=analyze_pathway(t,t.pathways[1])
    assert r.membership.complete and r.duration.value==pytest.approx(81) # 45 + 580/58 kg/h = 36 sec
    assert r.cost.value==pytest.approx(.515)
    assert r.energy.value==pytest.approx(.012)
    assert r.recovery.terminal_mass.value==1000
    copper=next(m for m in r.recovery.materials if m.material=="Copper")
    assert copper.yield_percent.value==100
    assert copper.purity[0][1].value==100
    assert len(r.processes)==2
    assert t.to_dict()==before

@pytest.mark.parametrize("index,seconds,cost",[(0,600,4.365),(1,144,1.060),(2,45,.415),(3,.36,.018)])
def test_source_reference_initial(index,seconds,cost):
    tree=source_cable_tree()
    time,amount=normalized_initial(tree.node("P"+str(index)),q(1,"kg"))
    assert time.value==pytest.approx(seconds)
    assert amount.value==pytest.approx(cost)
    assert time.assumed and "Theoretical" in time.assumptions[-1]
    assert tree.node("a-cable").mass.value is None

def test_cost_bases_discrepancy_partial_batch():
    p=Process(name="test",analysis=AnalysisParameters(cost_breakdown_complete=True,batch_mass=q(.6,"kg")))
    p.costs=[CostEntry("total",amount=q(10,"EUR")),CostEntry("labor",amount=q(20,"EUR/h")),
             CostEntry("fixed",amount=q(2,"EUR/execution")),CostEntry("batch",amount=q(1,"EUR/batch"))]
    result=process_cost(p,measured(q(1,"kg"),"g","mass"),measured(q(.1,"h"),"s","time"))
    assert result.reported.value==10
    assert result.breakdown.value==6
    assert result.discrepancy.value==4
    assert result.total.value==10
    p.costs=p.costs[1:]; p.analysis.cost_breakdown_complete=False
    assert not process_cost(p,measured(q(1,"kg"),"g","mass"),measured(q(.1,"h"),"s","time")).total.complete

def test_energy_range_factor_and_no_double_count():
    p=Process(analysis=AnalysisParameters(energy_range=EnergyRange(q(6,"kWh/t"),q(12,"kWh/t")),
                                        energy_carrier="electricity",
                                        electricity_factor=EmissionFactor(q(.2,"kg CO2e/kWh"),"Synthetic grid",2026)))
    mass=measured(q(1,"kg"),"g","mass"); time=measured(q(1,"h"),"s","time")
    r=process_energy(p,mass,time)
    assert r.value is None and r.lower==.006 and r.upper==.012
    emissions=environmental_analysis(p,mass,r).electricity_related
    assert emissions.lower==pytest.approx(.0012)
    assert emissions.upper==pytest.approx(.0024)
    p.analysis.power=q(100,"W")
    assert not process_energy(p,mass,time).complete
    p.analysis.energy_method="power"
    assert process_energy(p,mass,time).value==.1

def test_incomplete_route_partial_and_comparison_non_equivalent():
    t=synthetic_tree(); t.pathways[0].choices={}
    r=analyze_pathway(t,t.pathways[0])
    assert not r.duration.complete and r.membership.unresolved_ids
    t=source_cable_tree()
    r=compare_pathways(t,[t.pathways[0],t.pathways[3]])
    assert not r.comparable
    assert any("boundaries" in w for w in r.warnings)

def test_zero_unknown_not_applicable():
    assert measured(q(0,"kWh"),"kWh","energy").complete
    assert not measured(Quantity(unit="kWh"),"kWh","energy").complete
    assert measured(Quantity(unit="kWh",status=Status.NOT_APPLICABLE),"kWh","energy").status=="not_applicable"

def test_reported_time_not_double_counted_and_instruction_order():
    p=Process(timing=Timing(total=q(100,"s"),effective=q(50,"s"),waiting=q(20,"s")),
              analysis=AnalysisParameters(setup=q(30,"s")),instructions=[Instruction(duration=q(60,"s"))])
    r=processing_time(p,measured(q(1,"kg"),"g","mass"))
    assert r.duration.value==100 and r.instructions.value==60 and r.processing.value is None

def test_terminal_classification_does_not_invent_recovery():
    t=synthetic_tree()
    t.node("motor-copper").recovery_classification=None
    r=analyze_pathway(t,t.pathways[1]).recovery
    assert not next(m for m in r.materials if m.material=="Copper").yield_percent.complete
    assert r.warnings

def test_source_and_synthetic_valid_structures_distinct():
    for tree in (source_cable_tree(),synthetic_tree()):
        assert validate_tree(tree,completed=True).complete
    assert source_cable_tree().metadata["example_kind"]=="source-based"


def test_not_applicable_energy_and_reference_batch_limit_and_source_assumptions():
    from src.main.services.engineering.core import product
    p=Process(energy=[Quantity(unit="kWh",status=Status.NOT_APPLICABLE)])
    r=process_energy(p,measured(q(1,"kg"),"g","mass"),measured(q(1,"h"),"s","time"))
    assert r.status=="not_applicable" and r.value is None
    assert product(r,measured(q(1,"kg"),"g","mass"),"kWh").status=="not_applicable"
    p.analysis.batch_constrained=True
    time,cost=normalized_initial(p,q(1,"kg"))
    assert not time.complete and not cost.complete and time.value is None
    amount=q(1,"kg"); amount.calculation_basis="Explicit synthetic basis"
    assert "Explicit synthetic basis" in measured(amount,"g","mass").assumptions

def test_full_engineering_completeness_and_reported_values_are_distinct():
    tree=source_cable_tree()
    result=analyze_pathway(tree,tree.pathways[2])
    assert not result.complete
    assert any("415 EUR/t" in value for label,value in result.processes[0].reported if label=="Reported cost: total")

