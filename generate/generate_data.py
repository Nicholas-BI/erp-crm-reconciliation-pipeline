"""Generate a fictional ERP + CRM dataset for Ridgeline Industrial Supply.

Ridgeline is a made-up distributor of fasteners and MRO supplies. Every company,
person, part and number here is randomly generated from a fixed seed, so the
output is identical on every run.

The generator also plants known defects of the kind that show up when an ERP and
a CRM drift apart (missing IDs, duplicate records, owner mismatches, amounts that
don't tie out, blanked addresses, messy dates). Each planted defect is written to
data/planted_issues.json, an answer key the test suite uses to prove the data
quality checks catch all of them and nothing else.

Usage:  python generate/generate_data.py [--out data]
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

SEED = 20261214
START = date(2025, 1, 1)
AS_OF = date(2026, 11, 30)          # "today" for the current extracts
PRIOR_SNAPSHOT = date(2026, 10, 31)  # an earlier customer extract

N_CUSTOMERS = 140
N_PROSPECTS = 25

PLACES = [  # (city, state) - real places are fine, the companies in them are not
    ("Akron", "OH"), ("Canton", "OH"), ("Toledo", "OH"), ("Dayton", "OH"),
    ("Youngstown", "OH"), ("Mentor", "OH"), ("Elyria", "OH"), ("Mansfield", "OH"),
    ("Erie", "PA"), ("Pittsburgh", "PA"), ("Fort Wayne", "IN"), ("Elkhart", "IN"),
    ("Grand Rapids", "MI"), ("Flint", "MI"), ("Louisville", "KY"), ("Buffalo", "NY"),
    ("Rockford", "IL"), ("Waukesha", "WI"),
]
STATE_NAMES = {"OH": "Ohio", "PA": "Pennsylvania", "IN": "Indiana", "MI": "Michigan",
               "KY": "Kentucky", "NY": "New York", "IL": "Illinois", "WI": "Wisconsin"}

NAME_A = ["Lakeshore", "Ironbridge", "Maple Valley", "Summit", "Keystone", "Harbor Point",
          "Granite", "Redstone", "Blue Heron", "Twin Rivers", "Westfield", "Pioneer",
          "Copperline", "Oakmont", "Northgate", "Silver Creek", "Prairie", "Cascade",
          "Riverbend", "Ashford", "Bramble", "Cedar Ridge", "Driftwood", "Eastgate",
          "Fairhaven", "Glenwood", "Hollister", "Juniper", "Kingsley", "Larkspur"]
NAME_B = ["Tool & Die", "Machining", "Fabrication", "Plastics", "Assembly", "Welding",
          "Electric", "Hydraulics", "Controls", "Metal Works", "Industries", "Castings",
          "Stamping", "Precision", "Manufacturing"]
SUFFIX = ["Inc.", "LLC", "Co.", "Corp.", "Inc.", "LLC", ""]
STREETS = ["Industrial Pkwy", "Commerce Dr", "Enterprise Blvd", "Mill St", "Factory Rd",
           "Railroad Ave", "Canal St", "Technology Way", "Harvard Ave", "Progress Dr"]

REPS = [  # ERP rep code, first, last  (fictional people)
    ("R01", "Dana", "Whitfield"), ("R02", "Marcus", "Okafor"), ("R03", "Priya", "Raman"),
    ("R04", "Tom", "Bielski"), ("R05", "Alicia", "Moreno"), ("R06", "Grant", "Hollis"),
]
FORMER_REP = "R07"   # left the company; still on a few ERP customers, not in the CRM roster
HOUSE = "HOUSE"      # house accounts earn no commission

PRODUCT_GROUPS = {   # group: (cost range, margin range)
    "Fasteners": ((0.08, 4.0), (0.32, 0.46)),
    "Cutting Tools": ((6.0, 140.0), (0.28, 0.40)),
    "Abrasives": ((1.5, 35.0), (0.30, 0.45)),
    "Safety": ((2.0, 60.0), (0.25, 0.40)),
    "Fluid Power": ((12.0, 420.0), (0.22, 0.33)),
    "Electrical": ((3.0, 180.0), (0.20, 0.32)),
}
PART_WORDS = {
    "Fasteners": ["HEX BOLT 1/2-13 X 2 GR8", "SHCS M8 X 25 12.9", "FLAT WASHER 3/8 ZP",
                  "NYLOC NUT 5/16-18", "CARRIAGE BOLT 3/8 X 3", "THREAD ROD 1/2-13 X 36",
                  "SET SCREW M6 X 10", "LAG SCREW 3/8 X 4", "RIVET 3/16 AL", "U-BOLT 2 IN"],
    "Cutting Tools": ["END MILL 1/2 4FL CARB", "DRILL BIT 3/8 COBALT", "TAP 1/4-20 SPIRAL",
                      "INSERT CNMG 432", "REAMER 0.500 HSS", "HOLE SAW 2-1/4 BI-METAL"],
    "Abrasives": ["FLAP DISC 4-1/2 60G", "CUTOFF WHEEL 6 X .045", "SANDING BELT 2X72 80G",
                  "WIRE WHEEL 6 IN KNOT", "GRINDING WHEEL 7 IN"],
    "Safety": ["NITRILE GLOVE L 100PK", "SAFETY GLASS CLEAR", "EARPLUG 200PR",
               "CUT GLOVE A4 M", "FACE SHIELD 8X15"],
    "Fluid Power": ["HYD HOSE 1/2 2-WIRE 25FT", "PNEU CYL 2 BORE 6 STROKE", "SOLENOID VALVE 24VDC",
                    "FRL UNIT 1/2 NPT", "QUICK COUPLER 3/8"],
    "Electrical": ["PROX SENSOR M18 PNP", "CONTACTOR 3P 25A", "WIRE 14AWG THHN 500FT",
                   "TERMINAL BLOCK 20A", "PHOTO EYE RETRO", "CIRCUIT BREAKER 2P 20A"],
}

MONTH_SEASONALITY = {1: 0.86, 2: 0.92, 3: 1.06, 4: 1.04, 5: 1.08, 6: 1.02,
                     7: 0.88, 8: 1.00, 9: 1.07, 10: 1.10, 11: 0.98, 12: 0.80}


def money(x: float) -> float:
    return round(x + 1e-9, 2)


class Gen:
    def __init__(self, seed: int = SEED):
        self.r = random.Random(seed)
        self.planted: dict[str, list] = defaultdict(list)

    # ---------- master data ----------
    def make_names(self, n: int, used: set[str]) -> list[str]:
        out = []
        while len(out) < n:
            base = f"{self.r.choice(NAME_A)} {self.r.choice(NAME_B)}"
            if base in used:
                continue
            used.add(base)
            out.append(base)
        return out

    def customers(self):
        used: set[str] = set()
        bases = self.make_names(N_CUSTOMERS, used)
        self.prospect_bases = self.make_names(N_PROSPECTS, used)
        rep_weights = [r[0] for r in REPS]
        custs = []
        for i, base in enumerate(bases):
            city, state = self.r.choice(PLACES)
            suffix = self.r.choice(SUFFIX)
            name = f"{base} {suffix}".strip()
            created = START - timedelta(days=self.r.randint(30, 3000))
            if i >= N_CUSTOMERS - 4:   # four customers won in the last 2 months
                created = PRIOR_SNAPSHOT + timedelta(days=self.r.randint(1, 25))
            custs.append({
                "cust_num": 1001 + i,
                "cust_id": f"C{10000 + i * 7}",
                "base": base,
                "name": name,
                "address1": f"{self.r.randint(100, 9800)} {self.r.choice(STREETS)}",
                "city": city, "state": state, "zip": f"{self.r.randint(40000, 49999)}",
                "rep": self.r.choice(rep_weights),
                "terms": self.r.choice(["NET30", "NET30", "NET45", "2%10NET30"]),
                "created": created,
                # Pareto-ish size: a few big accounts, a long tail
                "size": min(self.r.paretovariate(1.8), 20.0),
            })
        # three house accounts, three still on the former rep
        for c in self.r.sample(custs[:N_CUSTOMERS - 4], 6)[:3]:
            c["rep"] = HOUSE
        for c in [c for c in custs if c["rep"] != HOUSE][:3]:
            c["rep"] = FORMER_REP
            self.planted["unmapped_rep_code"].append(c["cust_id"])
        self.planted["unmapped_rep_code"] = sorted(set(self.planted["unmapped_rep_code"]))
        self.custs = custs
        return custs

    def parts(self):
        parts = []
        n = 1
        for group, ((clo, chi), (mlo, mhi)) in PRODUCT_GROUPS.items():
            for desc in PART_WORDS[group]:
                for variant in range(self.r.randint(1, 3)):
                    cost = money(self.r.uniform(clo, chi))
                    margin = self.r.uniform(mlo, mhi)
                    parts.append({
                        "part_num": f"{group[:2].upper()}-{n:05d}",
                        "description": desc + ("" if variant == 0 else f" PK{(variant + 1) * 5}"),
                        "prod_group": group,
                        "unit_cost": cost,
                        "list_price": money(cost / (1 - margin)),
                        "uom": "EA",
                    })
                    n += 1
        self.parts_list = parts
        return parts

    # ---------- transactions ----------
    def orders(self):
        orders, lines = [], []
        order_num = 104000
        d = START
        while d <= AS_OF:
            if d.weekday() < 5:
                months_in = (d.year - START.year) * 12 + d.month - 1
                trend = 1 + 0.012 * months_in
                n_orders = max(0, int(self.r.gauss(5.2 * MONTH_SEASONALITY[d.month] * trend, 1.6)))
                active = [c for c in self.custs if c["created"] <= d]
                weights = [c["size"] for c in active]
                for _ in range(n_orders):
                    c = self.r.choices(active, weights=weights)[0]
                    order_num += 1
                    status = "Closed"
                    if self.r.random() < 0.02:
                        status = "Cancelled"
                    elif (AS_OF - d).days < 6:
                        status = "Open"
                    orders.append({"order_num": order_num, "cust_num": c["cust_num"],
                                   "order_date": d, "po_num": f"PO{self.r.randint(10000, 99999)}",
                                   "rep": c["rep"], "status": status})
                    n_lines = self.r.choice([1, 1, 2, 2, 3, 3, 4, 5, 6, 8])
                    big = self.r.random() < 0.12   # project buys drive the CRM deals
                    for ln, p in enumerate(self.r.sample(self.parts_list, n_lines), start=1):
                        base_qty = 250 if p["prod_group"] == "Fasteners" else 12
                        qty = max(1, int(self.r.lognormvariate(0, 0.9) * base_qty / max(1, p["unit_cost"] ** 0.5)))
                        if big:
                            qty *= self.r.randint(3, 8)
                        disc = self.r.choice([0, 0, 0, 0.05, 0.10, 0.15])
                        price = money(p["list_price"] * (1 - disc))
                        lines.append({"order_num": order_num, "order_line": ln, "part_num": p["part_num"],
                                      "order_qty": qty, "unit_price": price, "unit_cost": p["unit_cost"]})
            d += timedelta(days=1)
        self.orders_list, self.lines_list = orders, lines
        tot = defaultdict(float)
        for l in lines:
            tot[l["order_num"]] += l["order_qty"] * l["unit_price"]
        self.order_total = {k: money(v) for k, v in tot.items()}
        return orders, lines

    def invoices(self):
        inv, inv_num = [], 300000
        lines_by_order = defaultdict(list)
        for l in self.lines_list:
            lines_by_order[l["order_num"]].append(l)
        for o in self.orders_list:
            if o["status"] != "Closed":
                continue
            inv_num += 1
            inv_date = o["order_date"] + timedelta(days=self.r.randint(0, 9))
            if inv_date > AS_OF:
                inv_date = AS_OF
            for l in lines_by_order[o["order_num"]]:
                inv.append({"invoice_num": inv_num, "invoice_date": inv_date, "order_num": o["order_num"],
                            "order_line": l["order_line"], "part_num": l["part_num"], "ship_qty": l["order_qty"],
                            "unit_price": l["unit_price"], "unit_cost": l["unit_cost"], "type": "INV"})
            # ~2% of orders get a partial return as a credit memo
            if self.r.random() < 0.02 and inv_date + timedelta(days=30) <= AS_OF:
                l = self.r.choice(lines_by_order[o["order_num"]])
                inv_num += 1
                inv.append({"invoice_num": inv_num, "invoice_date": inv_date + timedelta(days=self.r.randint(5, 30)),
                            "order_num": o["order_num"], "order_line": l["order_line"], "part_num": l["part_num"],
                            "ship_qty": -max(1, l["order_qty"] // 4), "unit_price": l["unit_price"],
                            "unit_cost": l["unit_cost"], "type": "CM"})
        # Planted: two invoice lines for orders that came from a retired system and don't exist here
        for k in range(2):
            inv_num += 1
            p = self.r.choice(self.parts_list)
            bad_order = 99000 + k
            inv.append({"invoice_num": inv_num, "invoice_date": date(2025, 2, 3 + k), "order_num": bad_order,
                        "order_line": 1, "part_num": p["part_num"], "ship_qty": 50, "unit_price": p["list_price"],
                        "unit_cost": p["unit_cost"], "type": "INV"})
            self.planted["orphan_invoice_lines"].append(f"{inv_num}-1")
        self.inv_list = inv
        return inv

    # ---------- CRM ----------
    def crm(self):
        r = self.r
        owners = []
        for i, (code, first, last) in enumerate(REPS):
            owners.append({"owner_id": 51000 + i, "first_name": first, "last_name": last,
                           "email": f"{first.lower()}.{last.lower()}@ridgelinesupply.example",
                           "erp_rep_code": code, "active": "true"})
        owners.append({"owner_id": 51099, "first_name": "House", "last_name": "Account",
                       "email": "sales@ridgelinesupply.example", "erp_rep_code": HOUSE, "active": "true"})
        owner_by_rep = {o["erp_rep_code"]: o["owner_id"] for o in owners}
        rep_codes = [r_[0] for r_ in REPS]

        def variant(c, style):
            base = c["base"]
            if style == 0:
                return c["name"]
            if style == 1:
                return base.upper() + ("," + " INC" if "Inc" in c["name"] else "")
            if style == 2:
                return base.replace("&", "and") + " " + r.choice(["Inc", "LLC", "Company", ""])
            return base

        def state_variant(s):
            return r.choice([s, s, s, STATE_NAMES[s], s.lower() + " "])

        companies = []
        cid = 7700100
        eligible = [c for c in self.custs if c["rep"] != FORMER_REP]
        # Customers with real sales that never made it into the CRM
        sales = defaultdict(float)
        for o in self.orders_list:
            if o["status"] == "Closed":   # closed orders are the invoiced ones
                sales[o["cust_num"]] += self.order_total.get(o["order_num"], 0)
        small = sorted([c for c in eligible if sales[c["cust_num"]] > 0 and c["rep"] != HOUSE],
                       key=lambda c: sales[c["cust_num"]])[:40]
        erp_only = r.sample(small, 6)
        self.planted["erp_customer_missing_in_crm"] = sorted(c["cust_id"] for c in erp_only)
        in_crm = [c for c in self.custs if c not in erp_only]

        pool = [c for c in in_crm if c["rep"] not in (FORMER_REP, HOUSE)]
        picks = r.sample(pool, 20)
        missing_id = picks[0:6]     # ERP ID property blank; must be matched on name
        fuzzy = picks[6:8]          # blank ID and a typo in the name
        bad_id = picks[8:10]        # ERP ID typed wrong
        dupes = picks[10:13]        # created twice in the CRM
        owner_mismatch = picks[13:18]

        for c in in_crm:
            cid += 1
            erp_id = c["cust_id"]
            name = variant(c, r.choice([0, 0, 1, 2, 3]))
            owner = owner_by_rep.get(c["rep"], owner_by_rep[HOUSE])
            if c in missing_id:
                erp_id = ""
                name = variant(c, r.choice([1, 2, 3]))
                self.planted["crm_matched_by_name"].append(str(cid))
            if c in fuzzy:
                erp_id = ""
                b = c["base"]
                i = len(b) // 2 + 1
                name = b[:i] + b[i + 1:]  # drop a letter
                self.planted["crm_matched_fuzzy"].append(str(cid))
            if c in bad_id:
                erp_id = "C" + str(int(c["cust_id"][1:]) + 3)  # a number that doesn't exist (ids step by 7)
                self.planted["crm_erp_id_not_found"].append(str(cid))
            if c in owner_mismatch:
                others = [x for x in rep_codes if x != c["rep"]]
                owner = owner_by_rep[r.choice(others)]
                self.planted["owner_rep_mismatch"].append(c["cust_id"])
            companies.append({"company_id": cid, "name": name,
                              "domain": c["base"].lower().replace(" & ", "").replace(" ", "") + ".example",
                              "city": c["city"], "state": state_variant(c["state"]),
                              "erp_customer_id": erp_id if r.random() > 0.15 or not erp_id else f" {erp_id.lower()} ",
                              "owner_id": owner, "lifecycle_stage": "customer",
                              "created_at": datetime.combine(c["created"], datetime.min.time()) + timedelta(hours=r.randint(8, 17)),
                              "_cust": c})
            if c in dupes:
                cid += 1
                companies.append({"company_id": cid, "name": variant(c, 2), "domain": "",
                                  "city": c["city"], "state": state_variant(c["state"]),
                                  "erp_customer_id": c["cust_id"], "owner_id": owner,
                                  "lifecycle_stage": "customer",
                                  "created_at": datetime(2026, r.randint(1, 10), r.randint(1, 28), 10),
                                  "_cust": c})
                self.planted["crm_duplicate_companies"].append(c["cust_id"])

        for b in self.prospect_bases:  # leads that never bought; legitimately CRM-only
            cid += 1
            city, state = r.choice(PLACES)
            companies.append({"company_id": cid, "name": f"{b} {r.choice(SUFFIX)}".strip(),
                              "domain": b.lower().replace(" & ", "").replace(" ", "") + ".example",
                              "city": city, "state": state_variant(state), "erp_customer_id": "",
                              "owner_id": owner_by_rep[r.choice(rep_codes)],
                              "lifecycle_stage": r.choice(["lead", "opportunity", "lead"]),
                              "created_at": datetime(2026, r.randint(1, 11), r.randint(1, 28), 9), "_cust": None})
            self.planted["crm_only_prospects"].append(str(cid))

        for k in self.planted:
            self.planted[k] = sorted(set(self.planted[k]))

        # ---- deals: every large closed order has a won deal; plus open and lost pipeline
        company_for_cust = {}
        for co in companies:
            if co["_cust"] is not None and co["_cust"]["cust_num"] not in company_for_cust:
                company_for_cust[co["_cust"]["cust_num"]] = co
        deals, did = [], 990000
        big_orders = [o for o in self.orders_list
                      if o["status"] == "Closed" and self.order_total[o["order_num"]] >= 7500
                      and o["cust_num"] in company_for_cust]
        no_ref = set(o["order_num"] for o in r.sample(big_orders, 8))
        amt_off = set(o["order_num"] for o in r.sample([o for o in big_orders if o["order_num"] not in no_ref], 5))
        for o in big_orders:
            did += 1
            co = company_for_cust[o["cust_num"]]
            total = self.order_total[o["order_num"]]
            amount = money(total * r.uniform(0.995, 1.005))
            ref = r.choice([f"SO-{o['order_num']}", str(o["order_num"]), f"{o['order_num']}.0", f" {o['order_num']}"])
            if o["order_num"] in no_ref:
                ref = ""
                self.planted["deal_matched_without_ref"].append(str(did))
            if o["order_num"] in amt_off:
                amount = money(total * r.choice([0.80, 0.85, 1.12, 1.25]))
                self.planted["deal_amount_mismatch"].append(str(did))
            close = o["order_date"] - timedelta(days=r.randint(0, 10))
            deals.append({"deal_id": did, "company_id": co["company_id"],
                          "deal_name": f"{co['name']} - {self.r.choice(['Q', 'Project', 'Blanket PO', 'Line build'])} {o['po_num']}",
                          "amount": amount, "stage": "closedwon",
                          "close_date": datetime.combine(close, datetime.min.time()) + timedelta(hours=r.randint(13, 21)),
                          "owner_id": co["owner_id"], "erp_order_ref": ref})
        # Won deals with no ERP order (sales marked won, order never entered)
        for _ in range(4):
            did += 1
            co = r.choice([c for c in companies if c["_cust"] is not None])
            close = date(2026, r.randint(3, 9), r.randint(1, 28))
            deals.append({"deal_id": did, "company_id": co["company_id"], "deal_name": f"{co['name']} - Project",
                          "amount": money(r.uniform(8000, 40000)), "stage": "closedwon",
                          "close_date": datetime.combine(close, datetime.min.time()) + timedelta(hours=15),
                          "owner_id": co["owner_id"], "erp_order_ref": ""})
            self.planted["won_deal_without_order"].append(str(did))
        for _ in range(70):
            did += 1
            co = r.choice(companies)
            stage = r.choice(["appointmentscheduled", "qualifiedtobuy", "presentationscheduled",
                              "contractsent", "closedlost", "closedlost"])
            close = AS_OF + timedelta(days=r.randint(-200, 120)) if stage != "closedlost" else AS_OF - timedelta(days=r.randint(5, 600))
            deals.append({"deal_id": did, "company_id": co["company_id"], "deal_name": f"{co['name']} - Quote",
                          "amount": money(r.uniform(2000, 60000)), "stage": stage,
                          "close_date": datetime.combine(close, datetime.min.time()) + timedelta(hours=12),
                          "owner_id": co["owner_id"], "erp_order_ref": ""})
        for k in ("deal_matched_without_ref", "deal_amount_mismatch", "won_deal_without_order"):
            self.planted[k] = sorted(set(self.planted[k]))
        self.companies, self.owners, self.deals = companies, owners, deals


def fmt_erp_date(d: date, r: random.Random, messy: bool) -> str:
    # one of the ERP exports uses US-style dates for part of the year
    if messy and r.random() < 0.04:
        return d.strftime("%m/%d/%Y")
    return d.isoformat()


def write_csv(path: Path, rows: list[dict], cols: list[str]):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow(row)


def main(out: Path):
    g = Gen()
    g.customers(); g.parts(); g.orders(); g.invoices(); g.crm()
    r = random.Random(SEED + 1)
    raw = out / "raw"
    (raw / "history").mkdir(parents=True, exist_ok=True)

    # ---- ERP customers: prior snapshot and current extract
    cust_cols = ["CustNum", "CustID", "Name", "Address1", "City", "State", "Zip", "SalesRepCode", "TermsCode", "CreatedDate"]

    def cust_row(c, blank=False):
        return {"CustNum": c["cust_num"], "CustID": c["cust_id"], "Name": c["name"],
                "Address1": "" if blank else c["address1"], "City": "" if blank else c["city"],
                "State": c["state"], "Zip": "" if blank else c["zip"], "SalesRepCode": c["rep"],
                "TermsCode": c["terms"], "CreatedDate": c["created"].isoformat()}

    prior = [cust_row(c) for c in g.custs if c["created"] <= PRIOR_SNAPSHOT]
    write_csv(raw / "history" / f"erp_customers_{PRIOR_SNAPSHOT.isoformat()}.csv", prior, cust_cols)
    blanked = set(c["cust_id"] for c in r.sample([c for c in g.custs if c["created"] <= PRIOR_SNAPSHOT], 4))
    g.planted["address_regression"] = sorted(blanked)
    write_csv(raw / f"erp_customers_{AS_OF.isoformat()}.csv",
              [cust_row(c, c["cust_id"] in blanked) for c in g.custs], cust_cols)

    write_csv(raw / "erp_parts.csv",
              [{"PartNum": p["part_num"], "PartDescription": p["description"], "ProdGroup": p["prod_group"],
                "UnitCost": p["unit_cost"], "ListPrice": p["list_price"], "IUM": p["uom"]} for p in g.parts_list],
              ["PartNum", "PartDescription", "ProdGroup", "UnitCost", "ListPrice", "IUM"])

    write_csv(raw / "erp_orders.csv",
              [{"OrderNum": o["order_num"], "CustNum": o["cust_num"], "OrderDate": fmt_erp_date(o["order_date"], r, True),
                "PONum": o["po_num"], "SalesRepCode": o["rep"] if r.random() > 0.05 else f" {o['rep'].lower()}",
                "OrderStatus": o["status"]} for o in g.orders_list],
              ["OrderNum", "CustNum", "OrderDate", "PONum", "SalesRepCode", "OrderStatus"])

    # Planted: the order-line export repeats some rows (a known paging bug in the extract)
    lines = list(g.lines_list)
    dup = r.sample(lines, 15)
    g.planted["duplicate_order_lines"] = sorted(f"{l['order_num']}-{l['order_line']}" for l in dup)
    lines = lines + dup
    r.shuffle(lines)
    write_csv(raw / "erp_order_lines.csv",
              [{"OrderNum": l["order_num"], "OrderLine": l["order_line"], "PartNum": l["part_num"],
                "OrderQty": l["order_qty"], "UnitPrice": l["unit_price"]} for l in lines],
              ["OrderNum", "OrderLine", "PartNum", "OrderQty", "UnitPrice"])

    write_csv(raw / "erp_invoice_lines.csv",
              [{"InvoiceNum": i["invoice_num"], "InvoiceLine": i["InvoiceLine"], "InvoiceDate": i["invoice_date"].isoformat(),
                "InvoiceType": i["type"], "OrderNum": i["order_num"], "OrderLine": i["order_line"],
                "PartNum": i["part_num"], "ShipQty": i["ship_qty"], "UnitPrice": i["unit_price"],
                "UnitCost": i["unit_cost"]} for i in _number_invoice_lines(g.inv_list)],
              ["InvoiceNum", "InvoiceLine", "InvoiceDate", "InvoiceType", "OrderNum", "OrderLine", "PartNum",
               "ShipQty", "UnitPrice", "UnitCost"])

    # ---- CRM (exported from the CRM's API as CSV)
    write_csv(raw / "crm_owners.csv", g.owners, ["owner_id", "first_name", "last_name", "email", "erp_rep_code", "active"])
    write_csv(raw / "crm_companies.csv",
              [{**c, "created_at": c["created_at"].strftime("%Y-%m-%dT%H:%M:%S.000Z")} for c in g.companies],
              ["company_id", "name", "domain", "city", "state", "erp_customer_id", "owner_id", "lifecycle_stage", "created_at"])
    write_csv(raw / "crm_deals.csv",
              [{**d, "close_date": d["close_date"].strftime("%Y-%m-%dT%H:%M:%S.000Z")} for d in g.deals],
              ["deal_id", "company_id", "deal_name", "amount", "stage", "close_date", "owner_id", "erp_order_ref"])

    planted = {k: v for k, v in sorted(g.planted.items())}
    (out / "planted_issues.json").write_text(json.dumps(
        {"_note": "Answer key: defects deliberately planted by generate_data.py. Tests check the pipeline finds exactly these.",
         "as_of": AS_OF.isoformat(), **planted}, indent=2) + "\n")
    print(f"Wrote {len(g.custs)} customers, {len(g.parts_list)} parts, {len(g.orders_list)} orders, "
          f"{len(g.lines_list)} order lines, {len(g.inv_list)} invoice lines, {len(g.companies)} CRM companies, "
          f"{len(g.deals)} deals to {raw}")


def _number_invoice_lines(inv):
    n = defaultdict(int)
    for i in inv:
        n[i["invoice_num"]] += 1
        yield {**i, "InvoiceLine": n[i["invoice_num"]]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "data")
    main(ap.parse_args().out)
