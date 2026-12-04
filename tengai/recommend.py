"""Deterministic, inventory-grounded recommendations; no purchase authority."""

def suggest(c, fields, qty, unit):
    product, town, budget = fields['product'], fields['location'], fields['budget_cents']
    if not 1 <= qty <= 100:
        return None, 'Enter a quantity from 1 to 100.'
    rows = [dict(r) for r in c.execute('SELECT * FROM products WHERE name=? AND stock>0 AND cents>0 ORDER BY cents,id', (product,)) if unit is None or r['unit']==unit]
    local = [r for r in rows if r['location']==town]
    full = [r for r in local if r['stock']>=qty]
    def affordable(r, q):
        return budget is None or r['cents']*q<=budget
    # Preserve product, town, unit and budget. Only explicitly suggest a smaller amount.
    candidates=[]
    for r in local:
        q=min(qty-1,r['stock'],budget//r['cents'] if budget is not None else qty)
        if q>=1:
            candidates.append((q,r))
    if candidates:
        q,r=min(candidates,key=lambda x:(-x[0],x[1]['cents']*x[0],x[1]['id']))
        return {'kind':'smaller_quantity','option':r,'qty':q}, None
    # Other towns are not necessarily nearby; never imply distance or delivery.
    other=[r for r in rows if r['location']!=town and r['stock']>=qty and affordable(r,qty)]
    if other:
        return {'kind':'other_town','option':other[0],'qty':qty}, None
    if full and budget is not None:
        r=min(full,key=lambda r:r['cents']); price=r['cents']*qty
        return None, f'Cheapest local {qty} {r["unit"]} costs ${price/100:.2f}. No affordable smaller whole-unit option found. Try a different budget or product.'
    return None, 'No verified alternative found. Try another town, quantity or product.'


def semantic_offer(c, fields, candidate):
    """Only offer verified stock respecting the original quantity, town, unit and budget."""
    if not candidate or not fields.get('location'):
        return None
    q=fields['qty'] if fields['qty'] is not None else 1
    if not 1 <= q <= 100:
        return None
    unit=fields['unit']
    unit={'bags':'bag','litres':'litre','liters':'litre','chickens':'each'}.get(unit,unit)
    budget=fields['budget_cents']
    for row in c.execute('SELECT * FROM products WHERE name=? AND location=? AND stock>=? AND cents>0 ORDER BY cents,id',(candidate,fields['location'],q)):
        if (unit is None or row['unit']==unit) and (budget is None or row['cents']*q<=budget):
            return {'option':dict(row),'qty':q}
    return None
