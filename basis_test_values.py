"""Reference test values for the UST basis dashboard plan.

Reproduces CME's seven published conversion-factor examples and the three dated
test cases (A, B, C) and the Case A position figures quoted in the plan's
"Calculation specification". Standard library only: python3 basis_test_values.py
Prices in the test cases are hypothetical; dates, day counts and factors are exact.
"""
from datetime import date, timedelta
import calendar, json

QUARTERLY = {"ZN", "TN", "ZB", "UB", "TWE"}
MONTHLY = {"ZT", "Z3N", "ZF"}

def whole_months(d0, d1):
    m = (d1.year - d0.year) * 12 + (d1.month - d0.month)
    if d1.day < d0.day:
        m -= 1
    return m

def conversion_factor(contract, coupon, first_delivery_month_day, maturity):
    months = whole_months(first_delivery_month_day, maturity)
    n, z = divmod(months, 12)
    if contract in QUARTERLY:
        z = (z // 3) * 3
    if z < 7:
        v = z
    else:
        v = 3 if contract in QUARTERLY else z - 6
    a = 1 / 1.03 ** (v / 6)
    b = (coupon / 2) * (6 - v) / 6
    c = 1 / 1.03 ** (2 * n) if z < 7 else 1 / 1.03 ** (2 * n + 1)
    d = (coupon / 0.06) * (1 - c)
    f = a * (coupon / 2 + c + d) - b
    return round(f + 1e-12, 4), dict(n=n, z=z, v=v, a=a, b=b, c=c, d=d, raw=f)

def is_eom(d):
    return d.day == calendar.monthrange(d.year, d.month)[1]

def add_months(d, k, eom):
    y = d.year + (d.month - 1 + k) // 12
    m = (d.month - 1 + k) % 12 + 1
    last = calendar.monthrange(y, m)[1]
    return date(y, m, last if eom else min(d.day, last))

def coupon_dates_around(settle, maturity):
    eom = is_eom(maturity)
    k = 0
    nxt = maturity
    while True:
        prev = add_months(maturity, -6 * (k + 1), eom)
        if prev <= settle:
            return prev, add_months(maturity, -6 * k, eom)
        k += 1

def accrued(coupon_pct, settle, maturity):
    prev, nxt = coupon_dates_around(settle, maturity)
    return (coupon_pct / 2) * (settle - prev).days / (nxt - prev).days, prev, nxt

def coupons_between(settle, delivery, maturity):
    """coupon dates d with settle < d <= delivery"""
    eom = is_eom(maturity)
    out = []
    k = 0
    while True:
        d = add_months(maturity, -6 * k, eom)
        if d <= settle:
            break
        if d <= delivery:
            out.append(d)
        k += 1
    return sorted(out)

def price_from_yield(coupon_pct, settle, maturity, y):
    prev, nxt = coupon_dates_around(settle, maturity)
    w = (nxt - settle).days / (nxt - prev).days
    eom = is_eom(maturity)
    dates = []
    k = 0
    while True:
        d = add_months(maturity, -6 * k, eom)
        if d <= settle:
            break
        dates.append(d)
        k += 1
    dates.sort()
    pv = 0.0
    for i, d in enumerate(dates):
        cf = coupon_pct / 2 + (100 if d == maturity else 0)
        pv += cf / (1 + y / 2) ** (w + i)
    ai = (coupon_pct / 2) * (settle - prev).days / (nxt - prev).days
    return pv - ai

def yield_from_price(coupon_pct, settle, maturity, clean):
    lo, hi = -0.05, 0.30
    for _ in range(200):
        mid = (lo + hi) / 2
        if price_from_yield(coupon_pct, settle, maturity, mid) > clean:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2

def basis_measures(contract, coupon_pct, maturity, fdm, settle, delivery, clean, fut, repo, label):
    cf, parts = conversion_factor(contract, coupon_pct / 100, fdm, maturity)
    ai_s, prev_s, nxt_s = accrued(coupon_pct, settle, maturity)
    ai_d, prev_d, nxt_d = accrued(coupon_pct, delivery, maturity)
    X0 = clean + ai_s
    d = (delivery - settle).days
    cps = coupons_between(settle, delivery, maturity)
    C = sum(coupon_pct / 2 for _ in cps)
    C_T = sum((coupon_pct / 2) * (delivery - c).days / 360 for c in cps)
    invoice = cf * fut + ai_d
    gross = clean - cf * fut
    irr = (invoice + C - X0) / (X0 * d / 360 - C_T)
    carry = (ai_d - ai_s + C) - repo * (X0 * d / 360 - C_T)
    net = gross - carry
    net_identity = (X0 * d / 360 - C_T) * (repo - irr)
    fwd_clean = X0 * (1 + repo * d / 360) - C - repo * C_T - ai_d
    y = yield_from_price(coupon_pct, settle, maturity, clean)
    dv01 = (price_from_yield(coupon_pct, settle, maturity, y - 0.00005) - price_from_yield(coupon_pct, settle, maturity, y + 0.00005))
    out = dict(label=label, contract=contract, coupon=coupon_pct, maturity=str(maturity), first_day_delivery_month=str(fdm),
               settle=str(settle), delivery=str(delivery), days=d, cf=cf, cf_parts={k: (round(v, 7) if isinstance(v, float) else v) for k, v in parts.items()},
               ai_settle=round(ai_s, 6), ai_settle_days=((settle - prev_s).days, (nxt_s - prev_s).days),
               ai_delivery=round(ai_d, 6), ai_delivery_days=((delivery - prev_d).days, (nxt_d - prev_d).days),
               coupons=[str(c) for c in cps], coupon_days_to_delivery=[(delivery - c).days for c in cps],
               clean=clean, futures=fut, dirty=round(X0, 6), invoice=round(invoice, 6), gross_basis=round(gross, 6), gross_basis_32=round(gross * 32, 4),
               irr_pct=round(irr * 100, 4), repo_pct=repo * 100, carry=round(carry, 6), carry_32=round(carry * 32, 4), net_basis=round(net, 6), net_basis_32=round(net * 32, 4),
               net_identity=round(net_identity, 6), identity_gap=abs(net - net_identity), fwd_clean=round(fwd_clean, 6), fwd_minus_cfF=round(fwd_clean - cf * fut, 6),
               yield_pct=round(y * 100, 4), dv01_per_100=round(dv01, 6), dv01_per_100mm=round(dv01 * 1e6))
    return out

print("== CME conversion-factor examples ==")
cme = [("ZT", 5.0, date(2023, 12, 1), date(2025, 9, 30), 0.9835),
       ("Z3N", 4.625, date(2023, 12, 1), date(2026, 11, 15), 0.9637),
       ("ZF", 3.625, date(2024, 3, 1), date(2028, 5, 31), 0.9135),
       ("ZN", 4.125, date(2023, 12, 1), date(2030, 8, 31), 0.9003),
       ("TN", 4.5, date(2023, 12, 1), date(2033, 11, 15), 0.8904),
       ("ZB", 4.5, date(2024, 3, 1), date(2039, 8, 15), 0.8514),
       ("UB", 2.375, date(2023, 12, 1), date(2049, 11, 15), 0.5276)]
for c, cpn, fdm, mat, exp in cme:
    f, p = conversion_factor(c, cpn / 100, fdm, mat)
    print(c, cpn, mat, "n", p["n"], "z", p["z"], "v", p["v"], "->", f, "CME", exp, "OK" if abs(f - exp) < 1e-9 else "MISMATCH")
print("6% check:", conversion_factor("ZN", 0.06, date(2027, 3, 1), date(2034, 2, 15))[0], conversion_factor("ZF", 0.06, date(2027, 3, 1), date(2031, 11, 30))[0])

print("\n== calendar checks ==")
for d in [date(2026, 12, 9), date(2026, 12, 10), date(2027, 3, 1), date(2027, 3, 31), date(2027, 4, 5), date(2027, 2, 25), date(2027, 3, 26)]:
    print(d, d.strftime("%A"))

settle = date(2026, 12, 10)
fdm = date(2027, 3, 1)
A = basis_measures("ZN", 4.0, date(2033, 11, 30), fdm, settle, date(2027, 3, 31), 99.5, 111 + 10 / 32, 0.0370, "A: ZN, no coupon before delivery")
B = basis_measures("ZF", 3.875, date(2031, 6, 30), fdm, settle, date(2027, 4, 5), 99 + 28.5 / 32, 108 + 13.75 / 32, 0.0370, "B: ZF, one coupon before delivery")
Cx = basis_measures("ZF", 3.75, date(2031, 11, 30), fdm, settle, date(2027, 4, 5), 99 + 8 / 32, 108 + 13.75 / 32, 0.0370, "C: ZF, one-month rounding z>=7, delivery after month-end")
for ex in (A, B, Cx):
    print("\n==", ex["label"])
    for k, v in ex.items():
        if k != "label":
            print(f"  {k}: {v}")

# ---- Example A position economics, USD 100mm face ----
print("\n== Example A position, USD 100mm face ==")
face = 100_000_000
a = face / 100
cf = A["cf"]
# exact (unrounded) dirty price and invoice price per 100 face
X0 = A["clean"] + A["coupon"] / 2 * A["ai_settle_days"][0] / A["ai_settle_days"][1]
inv = A["cf"] * A["futures"] + A["coupon"] / 2 * A["ai_delivery_days"][0] / A["ai_delivery_days"][1]
d = A["days"]
contracts_exact = face * cf / 100_000
contracts = round(contracts_exact)
print("contracts exact", contracts_exact, "rounded", contracts)
purchase = a * X0
for r in (0.0370, 0.0380, 0.0390, 0.0400, 0.0420):
    interest = purchase * r * d / 360
    pnl = a * inv - purchase - interest
    print(f"  repo {r*100:.4f}%: interest {interest:,.0f}  P&L {pnl:,.0f}")
locked = a * inv - purchase - purchase * 0.0370 * d / 360
print("locked P&L at 3.70%:", round(locked), " = -a*net:", round(-a * A["net_basis"]))
print("locked edge bp:", round((A["irr_pct"] - 3.70) * 100, 2), " invested:", round(purchase))
print("P&L per 1bp of repo:", round(purchase * 0.0001 * d / 360))
# reference charges
hair = 0.02; ftp = 0.0040; bs = 0.0015; im_pct = 0.02
fut_notional = contracts * 100_000 * A["futures"] / 100
hair_cost = purchase * hair * ftp * d / 360
im_cost = fut_notional * im_pct * ftp * d / 360
bs_cost = purchase * bs * d / 360
print("haircut cash", round(purchase * hair), "funding cost", round(hair_cost))
print("futures notional", round(fut_notional), "IM cash at 2%", round(fut_notional * im_pct), "funding cost", round(im_cost))
print("balance-sheet charge at 15bp", round(bs_cost), " at 5bp", round(purchase * 0.0005 * d / 360), " at 50bp", round(purchase * 0.0050 * d / 360))
print("net after reference charges:", round(locked - hair_cost - im_cost - bs_cost))
hurdle_bp = (hair * ftp + (fut_notional * im_pct / purchase) * ftp + bs) * 1e4
print("hurdle in bp of annualised edge:", round(hurdle_bp, 2), "components:", round(hair * ftp * 1e4, 2), round((fut_notional * im_pct / purchase) * ftp * 1e4, 2), round(bs * 1e4, 2))
print("break-even term repo after charges %:", round(A["irr_pct"] - hurdle_bp / 100, 4))
# DV01 and stress cash
dv01 = A["dv01_per_100mm"]
print("bond DV01 per 100mm:", dv01, " futures DV01 per contract (CTD/CF):", round(dv01 / 1000 / cf, 2), " position futures DV01:", round(contracts * dv01 / 1000 / cf))
for bp in (25, 50, 100):
    print(f"  VM on a {bp}bp rally (approx DV01 x bp): {dv01*bp:,.0f}")
print("tick value 1/32 on 100mm face:", face / 100 / 32)

print("exact IRR A:", (A["invoice"] - A["dirty"]) / (A["dirty"] * 111 / 360) * 100)
for bsbp in (5, 15, 40, 50):
    print("bs", bsbp, "net:", round(locked - hair_cost - im_cost - purchase * bsbp / 1e4 * d / 360))
print("book: 1.5bn 10y-equiv DV01 per leg:", round(dv01 * 15), " VM 50bp:", round(dv01 * 15 * 50), " 10bp of 1.5bn:", 1.5e9 * 0.001)
