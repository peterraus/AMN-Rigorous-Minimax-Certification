"""Adaptive Arb/Acb certificate for fixed switched-bank candidates.

The domain is covered by a dyadic partition of the closed Cayley square.
Boxes are discarded only when an Arb lower bound on |w| exceeds tanh(R/2).
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
import hashlib
import heapq
import json
import math
import time
from typing import Any
import tracemalloc

from flint import acb, arb, ctx

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "certification_v1_3b"))
import certifier as v13

_INTERVAL_EVALUATIONS = 0


@dataclass(frozen=True, order=True)
class Cell:
    x0: str
    x1: str
    y0: str
    y1: str
    depth: int = 0

    def intervals(self):
        return arb(self.x0).union(arb(self.x1)), arb(self.y0).union(arb(self.y1))

    def children(self):
        x0, x1, y0, y1 = map(Decimal, (self.x0, self.x1, self.y0, self.y1))
        xm, ym = (x0+x1)/2, (y0+y1)/2
        vals = ((x0,xm,y0,ym),(xm,x1,y0,ym),(x0,xm,ym,y1),(xm,x1,ym,y1))
        return tuple(Cell(*(format(q,'f') for q in v), self.depth+1) for v in vals)

    def record(self):
        return {"x": [self.x0,self.x1], "y": [self.y0,self.y1], "depth": self.depth}


def _modulus_lower(x: arb, y: arb) -> arb:
    dx = arb(0) if x.contains(0) else abs(x).lower()
    dy = arb(0) if y.contains(0) else abs(y).lower()
    return (dx*dx+dy*dy).sqrt()


def _power_bounds(matrix, source, w):
    global _INTERVAL_EVALUATIONS
    _INTERVAL_EVALUATIONS += 1
    a,b=matrix[0]; c,d=matrix[1]
    one=acb(1)
    den = (a*50*(one+w)+b*(one-w)
           +source*(c*50*(one+w)+d*(one-w)))
    den_lower=_modulus_lower(den.real,den.imag)
    if not den_lower > 0:
        return None
    r2 = abs(w.real).upper()**2 + abs(w.imag).upper()**2
    num_lower=4*source.real*50*(1-r2)
    num_upper=(4*source.real*50*(1-w.real*w.real-w.imag*w.imag)).upper()
    if not num_lower > 0 or not num_lower.is_finite() or not num_upper.is_finite():
        return None
    if not den.is_finite():
        return None
    den_upper2 = abs(den.real).upper()**2 + abs(den.imag).upper()**2
    if not den_upper2 > 0:
        return None
    lower=(num_lower.lower()/den_upper2).lower()
    denominator_lower2=den_lower.lower().lower()**2
    if not denominator_lower2 > 0:
        return None
    upper=(num_upper.upper()/denominator_lower2).upper()
    return lower,upper


def _power_interval(matrix, source, w):
    bounds=_power_bounds(matrix,source,w)
    if bounds is None:
        raise ArithmeticError("transducer power interval is not bounded away from singular conditions")
    return bounds[0]


def _active_set(bounds):
    """Exclude state s only if another state's infimum exceeds sup(T_s)."""
    retained=[]; excluded=[]
    for i,bound in enumerate(bounds):
        dominator=None
        if bound is not None:
            for j,other in enumerate(bounds):
                if i!=j and other is not None and bound[1] < other[0]:
                    dominator=j
                    break
        if dominator is None:
            retained.append(i)
        else:
            excluded.append((i,dominator))
    return retained,excluded


def _point_power(matrix, source, w):
    a,b=matrix[0]; c,d=matrix[1]
    one=acb(1)
    den=a*50*(one+w)+b*(one-w)+source*(c*50*(one+w)+d*(one-w))
    modulus_lower=_modulus_lower(den.real,den.imag)
    if not modulus_lower > 0:
        raise ArithmeticError("point transducer denominator is not separated from zero")
    num=(4*source.real*50*(1-w.real*w.real-w.imag*w.imag)).upper()
    den_lower2=modulus_lower**2
    return (num.upper()/den_lower2).upper()


def _hyperbolic_cell_enclosure(cell):
    """Return midpoint and a rigorous hyperbolic radius enclosing the box."""
    x0,x1,y0,y1=map(Decimal,(cell.x0,cell.x1,cell.y0,cell.y1))
    cx,cy=(x0+x1)/2,(y0+y1)/2
    hx,hy=(x1-x0)/2,(y1-y0)/2
    wcenter=acb(arb(format(cx,'f')),arb(format(cy,'f')))
    cx_ball,cy_ball=arb(format(cx,'f')),arb(format(cy,'f'))
    ex=arb(format(hx,'f'))+cx_ball.rad().upper()
    ey=arb(format(hy,'f'))+cy_ball.rad().upper()
    euc_radius=(ex**2+ey**2).sqrt()
    x,y=cell.intervals()
    w_abs_upper=(abs(x).upper()**2+abs(y).upper()**2).sqrt().upper()
    center_abs_upper=abs(wcenter).upper()
    if not (w_abs_upper < 1 and center_abs_upper < 1):
        return wcenter,None
    denominator_lower=(1-center_abs_upper*w_abs_upper).lower()
    if not denominator_lower > 0:
        return wcenter, None
    ratio_upper=(euc_radius.upper()/denominator_lower).upper()
    if not (ratio_upper >= 0 and ratio_upper < 1):
        return wcenter, None
    return wcenter,(2*ratio_upper.atanh()).upper()


def _r003b_cell_lower(matrix,source,cell,precision):
    global _INTERVAL_EVALUATIONS
    _INTERVAL_EVALUATIONS += 1
    cert=v13.certify_abcd(matrix,source,eta=v13._arb("0.5"),
        domain_center_ohm=v13._acb("50"),domain_radius=v13._arb("0.5"),
        start_precision_bits=precision,max_precision_bits=precision)
    if cert.status not in ("certified","condition_false","empty_ball") or cert.status=="empty_ball":
        return arb(0)
    wcenter,cell_radius=_hyperbolic_cell_enclosure(cell)
    if cell_radius is None:
        return arb(0)
    one=acb(1)
    ws=(cert.center-50)/(cert.center+50)
    if not abs(ws).upper() < 1:
        return arb(0)
    den=one-ws.conjugate()*wcenter
    den_lower=_modulus_lower(den.real,den.imag)
    if not den_lower > 0:
        return arb(0)
    ratio_upper=(abs(wcenter-ws).upper()/den_lower).upper()
    if not (ratio_upper >= 0 and ratio_upper < 1):
        return arb(0)
    center_distance=(2*ratio_upper.atanh()).upper()
    total_distance=(center_distance+cell_radius).upper()
    cosh_upper=(total_distance/2).cosh().upper()
    denominator_upper=cosh_upper**2
    if not denominator_upper > 0:
        return arb(0)
    return (cert.t_max.lower()/denominator_upper).lower()


def _locked_witnesses(config):
    """Load the benchmark's canonical finite sets; no parameter search occurs."""
    sim=str(v13.SIM_DIR)
    if sim not in sys.path:
        sys.path.insert(0,sim)
    from optimization_engine import BenchmarkObjective
    engine=BenchmarkObjective(v13.SIM_DIR/"benchmark_config.json")
    points=[]
    for i,z in enumerate(engine.training_loads):
        points.append((f"training:{i}",float(z.real),float(z.imag)))
    for i,z in enumerate(engine.validation_loads):
        points.append((f"validation:{i}",float(z.real),float(z.imag)))
    return points


def _verified_witness_w(z, radius):
    """Return a Cayley point only when its full Arb enclosure is inside Omega."""
    denominator=z+50
    if denominator.contains(0):
        return None
    w=(z-50)/denominator
    if abs(w).upper() <= radius:
        return w
    return None


def _evaluate_witness(label,z,w,matrices,codes,frequencies,source):
    best=None
    for f in frequencies:
        values=[(_point_power(m,source,w),code) for code,m in zip(codes,matrices[f])]
        envelope=max(values,key=lambda q:q[0])
        record={"upper":envelope[0],"point":label,"z":z,"w":w,
                "frequency_hz":str(f),"active_code":list(envelope[1])}
        if best is None or record["upper"]<best["upper"]:
            best=record
    return best


def _cell_witness(cell,radius):
    x0,x1,y0,y1=map(Decimal,(cell.x0,cell.x1,cell.y0,cell.y1))
    cx,cy=(x0+x1)/2,(y0+y1)/2
    w=acb(arb(format(cx,'f')),arb(format(cy,'f')))
    one=acb(1)
    if abs(w).upper() > radius:
        px=Decimal(0) if x0<=0<=x1 else (x0 if x0>0 else x1)
        py=Decimal(0) if y0<=0<=y1 else (y0 if y0>0 else y1)
        w=acb(arb(format(px,'f')),arb(format(py,'f')))
    if not abs(w).upper() <= radius:
        return None
    den=one-w
    if den.contains(0):
        return None
    z=50*(one+w)/den
    if not z.real > 0:
        return None
    return z,w


def _witness_upper(config,family,vector,frequencies,source,radius,precision):
    points=_locked_witnesses(config)
    valid=[]; outside=[]
    for label,re,im in points:
        z=acb(v13._arb(re),v13._arb(im))
        w=_verified_witness_w(z,radius)
        if w is not None:
            valid.append((label,z,w))
        else:
            outside.append(label)
    if not valid:
        raise ArithmeticError("no locked witness point was rigorously verified inside Omega")
    codes=[tuple((mask>>bit)&1 for bit in range(6)) for mask in range(64)]
    matrices={f:[v13.build_abcd(config,family,vector,f,c) for c in codes]
              for f in frequencies}
    best=None
    for label,z,w in valid:
        record=_evaluate_witness(label,z,w,matrices,codes,frequencies,source)
        if best is None or record["upper"]<best["upper"]:
            best=record
    return best,{"candidate_points":len(points),"verified_inside_points":len(valid),
                 "rejected_points":len(outside),"validation_points_used":sum(p[0].startswith("validation:") for p in valid),
                 "training_points_used":sum(p[0].startswith("training:") for p in valid)},matrices,codes


def _cell_bounds(cell, radius, config, family, vector, frequencies, source, precision,
                 use_r003b=True, use_dominance=True):
    x,y=cell.intervals()
    if _modulus_lower(x,y) > radius:
        return None
    # Cancel the Cayley denominator analytically. This avoids interval
    # dependency in Z while preserving the exact transducer-power identity.
    w=acb(x,y)
    codes=[tuple((mask>>bit)&1 for bit in range(6)) for mask in range(64)]
    lows=[]; detail=[]; method_frequency={k:[] for k in ("direct_lower","r003b_lower")}
    excluded_total=0; active_counts=[]
    for f in frequencies:
        matrices=[v13.build_abcd(config,family,vector,f,code) for code in codes]
        direct_bounds=[]
        for m in matrices:
            try:
                direct_bounds.append(_power_bounds(m,source,w))
            except (ArithmeticError,ZeroDivisionError,ValueError):
                direct_bounds.append(None)
        if use_dominance:
            retained,excluded=_active_set(direct_bounds)
        else:
            retained=list(range(len(codes))); excluded=[]
        excluded_total+=len(excluded); active_counts.append(len(retained))
        code_lows=[]; code_detail=[]
        for code in codes:
            i=len(code_detail); m=matrices[i]
            direct=direct_bounds[i][0] if direct_bounds[i] is not None else arb(0)
            r003b=(_r003b_cell_lower(m,source,cell,precision)
                   if use_r003b and i in retained else arb(0))
            chosen=max(direct,r003b)
            code_lows.append(chosen)
            code_detail.append({"code":list(code),"direct_lower":direct,
                               "r003b_lower":r003b,"combined_lower":chosen,
                               "potentially_active":i in retained,
                               "dominated_by":next((codes[j] for k,j in excluded if k==i),None)})
        frequency_lower=max(code_lows[i] for i in retained)
        for method in method_frequency:
            method_frequency[method].append(max(code_detail[i][method] for i in retained))
        lows.append(frequency_lower)
        detail.append({"frequency_hz":str(f),"lower":frequency_lower,
                       "active_codes":[code_detail[i]["code"] for i in retained
                                       if code_detail[i]["combined_lower"]==frequency_lower],
                       "potentially_active_codes":[code_detail[i]["code"] for i in retained],
                       "excluded_codes":[{"code":codes[i],"dominated_by":codes[j]}
                                          for i,j in excluded],
                       "code_bounds":code_detail})
    active_frequency=min(range(len(lows)),key=lambda i:lows[i])
    return {"lower":min(lows),"critical_frequency_hz":str(frequencies[active_frequency]),
            "active_codes":detail[active_frequency]["active_codes"],
            "excluded_states":excluded_total,
            "potentially_active_state_counts":active_counts,
            "contains_multiple_potentially_active_states":any(n>1 for n in active_counts),
            "frequency_bounds":[{"frequency_hz":d["frequency_hz"],"lower":d["lower"],
                                  "active_codes":d["active_codes"],
                                  "potentially_active_codes":d["potentially_active_codes"],
                                  "excluded_codes":d["excluded_codes"]} for d in detail],
            "methods":{method:min(bounds) for method,bounds in method_frequency.items()}}


def _certify(family: str, seed: int, *, variant="D", max_cells=64,
             precision=128, gap_target="1e-4"):
    global _INTERVAL_EVALUATIONS
    _INTERVAL_EVALUATIONS=0
    use_r003b=variant in ("B","C","D")
    use_dominance=variant in ("C","D")
    use_local_witnesses=variant=="D"
    sim=v13.SIM_DIR
    cfg=v13._read_config(sim/"benchmark_config.json")
    run=json.loads((v13.RESULTS_DIR/f"{family}_seed_{seed}.json").read_text())
    vector=[float(q) for q in run["locked_vector_normalized"]]
    frequencies=cfg["model"]["frequencies_hz"]
    source=v13._acb(*cfg["model"]["source_ohm"])
    radius=(v13._arb("0.5")/2).tanh()
    # Decimal endpoints form an exact closed square containing the disk.
    # Decimal endpoint is deliberately outward of tanh(1/4).
    r=Decimal("0.24491866240371")
    root=Cell(str(-r),str(r),str(-r),str(r))
    started=time.perf_counter(); cpu_started=time.process_time(); tracemalloc.start()
    input_paths=[sim/"BENCHMARK_PROTOCOL.md",sim/"benchmark_config.json",sim/"model.py",
                 sim/"optimization_engine.py",sim/"de_adapter.py",sim/"verify_benchmark.py",
                 v13.HERE/"certifier.py",
                 Path(__file__).resolve(),
                 v13.RESULTS_DIR/"FULL_BENCHMARK_REPORT.json",
                 v13.RESULTS_DIR/f"{family}_seed_{seed}.json"]
    input_hashes={p.relative_to(sim.parent.parent).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in input_paths}
    pending=[]; unresolved=[]; serial=0
    lb=_cell_bounds(root,radius,cfg,family,vector,frequencies,source,precision,
                    use_r003b,use_dominance)
    heapq.heappush(pending,(lb["lower"].lower(),serial,root,lb)); serial+=1
    witness, witness_counts,matrices,codes=_witness_upper(
        cfg,family,vector,frequencies,source,radius,precision)
    upper=witness["upper"]
    visited=1; outside_domain=0; objective_pruned=0; local_witnesses=0
    while pending:
        while pending and pending[0][0] > upper:
            heapq.heappop(pending); objective_pruned+=1
        if not pending or visited + 4 > max_cells:
            break
        global_lower=pending[0][0]
        if upper-global_lower <= v13._arb(gap_target):
            break
        _,_,cell,cell_lb=heapq.heappop(pending)
        for child in cell.children():
            clb=_cell_bounds(child,radius,cfg,family,vector,frequencies,source,precision,
                             use_r003b,use_dominance)
            visited+=1
            if clb is None:
                outside_domain+=1
                continue
            point=_cell_witness(child,radius) if use_local_witnesses else None
            if point is not None:
                local_witnesses+=1
                zpoint,wpoint=point
                candidate=_evaluate_witness(f"cell:{serial}",zpoint,wpoint,
                                            matrices,codes,frequencies,source)
                if candidate["upper"]<upper:
                    witness=candidate; upper=candidate["upper"]
            if clb["lower"].lower() <= upper:
                heapq.heappush(pending,(clb["lower"].lower(),serial,child,clb)); serial+=1
            else:
                objective_pruned+=1
    # Nonempty box bounds are retained, including all unresolved boundary boxes.
    unresolved=[(c,b) for _,_,c,b in pending]
    lower=min((b["lower"].lower() for _,_,_,b in pending), default=upper)
    methods={name:min((b["methods"][name] for _,_,_,b in pending),default=arb(upper))
             for name in ("direct_lower","r003b_lower")}
    multiple_active=sum(b["contains_multiple_potentially_active_states"]
                        for _,_,_,b in pending)
    excluded_states=sum(b["excluded_states"] for _,_,_,b in pending)
    _,peak_memory_bytes=tracemalloc.get_traced_memory(); tracemalloc.stop()
    return {
        "variant":variant,
        "status":"certified" if upper-lower<=v13._arb(gap_target) else "resource_limit",
        "stop_reason":("gap_target_met" if upper-lower<=v13._arb(gap_target) else
                       "cell_budget" if pending else "all_cells_resolved"),
        "family":family,"seed":seed,"precision_bits":precision,
        "L":v13._ball_record(lower),"U":v13._ball_record(upper),
        "gap":v13._ball_record(upper-lower),
        "upper_w":{"re":str(witness["w"].real),"im":str(witness["w"].imag)},
        "upper_frequency_hz":witness["frequency_hz"],"visited_cells":visited,
        "domain_excluded_cells":outside_domain,"global_upper_pruned_cells":objective_pruned,
        "unresolved_cells_with_multiple_potentially_active_states":multiple_active,
        "rigorously_excluded_state_cell_pairs_in_unresolved_cells":excluded_states,
        "upper_active_switch_codes":[witness["active_code"]],
        "upper_witness_point":witness["point"],
        "upper_load_point_ohm":{"re":str(witness["z"].real),"im":str(witness["z"].imag)},
        "witness_counts":{**witness_counts,"verified_cell_witnesses_evaluated":local_witnesses},
        "cell_priority":"lowest rigorous lower bound first; creation serial breaks ties",
        "lower_bound_method_minima":{"direct":v13._ball_record(methods["direct_lower"]),
                                       "r003b":v13._ball_record(methods["r003b_lower"])},
        "unresolved_cells":[{"cell":c.record(),"lower_envelope":v13._ball_record(b["lower"]),
                              "critical_frequency_hz":b["critical_frequency_hz"],
                              "active_codes":b["active_codes"],
                              "excluded_states":b["excluded_states"],
                              "potentially_active_state_counts":b["potentially_active_state_counts"],
                              "contains_multiple_potentially_active_states":b["contains_multiple_potentially_active_states"],
                              "frequency_excluded_codes":[f["excluded_codes"] for f in b["frequency_bounds"]],
                              "frequency_bounds":[{"frequency_hz":f["frequency_hz"],
                                  "lower":v13._ball_record(f["lower"]),"active_codes":f["active_codes"]}
                                  for f in b["frequency_bounds"]]}
                             for _,_,c,b in pending],
        "elapsed_seconds":time.perf_counter()-started,
        "cpu_seconds":time.process_time()-cpu_started,
        "peak_traced_memory_bytes":peak_memory_bytes,
        "interval_bound_evaluations":_INTERVAL_EVALUATIONS,
        "input_sha256":input_hashes,
        "objective":"min_f min_{Z in Omega} max_s T_s(Z,f)",
        "domain":"|w| <= tanh(0.25), w=(Z-50)/(Z+50)",
        "method":"Arb/Acb outward interval enclosure; dyadic closed square partition; only verified outside-disk boxes excluded",
        "limitation":"resource-limited outputs are not certificates; witness finite sets are not used for parameter selection"
    }


def certify(family: str, seed: int, *, variant="D", max_cells=64,
            precision=128, gap_target="1e-4"):
    """Run all interval construction and decisions at the requested precision."""
    with ctx.workprec(precision):
        return _certify(family, seed, variant=variant, max_cells=max_cells,
                        precision=precision, gap_target=gap_target)


if __name__ == "__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--max-cells",type=int,default=64)
    p.add_argument("--precision",type=int,default=128)
    p.add_argument("--variant",choices=("A","B","C","D"),default="D")
    p.add_argument("--output",type=Path,default=Path(__file__).with_name("latest_run_v1_4b.json"))
    args=p.parse_args()
    results=[certify("binary",110,variant=args.variant,max_cells=args.max_cells,precision=args.precision),
             certify("nonbinary",102,variant=args.variant,max_cells=args.max_cells,precision=args.precision)]
    args.output.write_text(json.dumps({"certificates":results},indent=2)+"\n")
