"""Single-register supermarket demo. All monetary amounts are integer fen."""
from pathlib import Path
import json
import re
from copy import deepcopy


def money(n):
    return f'{n//100}.{n%100:02}'


class Basket:
    def __init__(self, original=''):
        self.original = original
        self.lines = {}

    def total(self):
        return sum(q * price for q, price in self.lines.values())

    def add(self, sku, qty, price, limit):
        count = self.lines.get(sku, [0])[0] + qty
        if count > limit:
            raise ValueError(f'Limit for {sku} is {limit} in this basket')
        self.lines[sku] = [count, price]


class Ledger:
    def __init__(self, path):
        self.path = Path(path)
        self.data = json.loads(self.path.read_text()) if self.path.exists() else {
            'stock': dict(A=20, B=15, C=12), 'records': {}}

    def remaining(self, original, sku):
        records = self.data['records']
        sold = records[original]['lines'].get(sku, [0])[0]
        return sold - sum(r['lines'].get(sku, [0])[0] for r in records.values()
                          if r['original'] == original)

    def post(self, basket, cash):
        state = deepcopy(self.data)
        records = state['records']
        key = ('R' if basket.original else 'S') + str(len(records)+1).zfill(3)
        for sku, (q, price) in basket.lines.items():
            state['stock'][sku] += q if basket.original else -q
        records[key] = dict(lines=deepcopy(basket.lines), original=basket.original,
                            total=basket.total(), cash=cash)
        tmp = self.path.with_suffix('.tmp')
        tmp.write_text(json.dumps(state, indent=2))
        tmp.replace(self.path)
        self.data = state
        return key


class Register:
    catalog = {'A': ('Milk', 450), 'B': ('Bread', 600), 'C': ('Tea', 320)}

    def __init__(self, ledger):
        self.ledger = ledger
        self.start()

    def start(self, original=''):
        if original:
            record = self.ledger.data['records'].get(original)
            if not record or record['original']:
                raise ValueError('Enter an original sale ID')
        self.basket = Basket(original)

    def enter(self, sku, quantity):
        b = self.basket
        if sku not in self.catalog or not re.fullmatch('[1-9][0-9]{0,5}', quantity):
            raise ValueError('Use A, B or C and a positive whole quantity')
        if b.original:
            lines = self.ledger.data['records'][b.original]['lines']
            if sku not in lines:
                raise ValueError('Item absent from this sale')
            price = lines[sku][1]
            limit = self.ledger.remaining(b.original, sku)
        else:
            price = self.catalog[sku][1]
            limit = self.ledger.data['stock'][sku]
        b.add(sku, int(quantity), price, limit)

    def finish(self, tender=''):
        b = self.basket
        if not b.lines:
            raise ValueError('Add an item first')
        cash = b.total()
        if not b.original:
            if not re.fullmatch(r'[0-9]{1,9}(\.[0-9]{1,2})?', tender):
                raise ValueError('Use an amount such as 20.00')
            whole, _, part = tender.partition('.')
            cash = int(whole)*100 + int(part.ljust(2, '0'))
            if cash < b.total():
                raise ValueError('Insufficient cash')
        key = self.ledger.post(b, cash)
        self.start()
        return key


if __name__ == '__main__':
    import tkinter as tk
    import sys
    demo = '--demo' in sys.argv
    if demo:
        import tempfile
        temp = tempfile.TemporaryDirectory()
        path = Path(temp.name)/'demo.json'
    else:
        path = Path(__file__).with_name('store.json')
    pos = Register(Ledger(path))
    root = tk.Tk()
    root.title('Market   /   Register 01')
    root.configure(bg='#eff5f6')
    root.geometry('750x470+40+40')
    def label(x,y,text,size=12):
        v = tk.Label(root,text=text,font=('Segoe UI',size,'bold'),bg='#eff5f6',fg='#10364a',anchor='w')
        v.place(x=x,y=y)
        return v
    def field(x,title,val):
        label(x,104,title,10)
        v = tk.StringVar(value=val)
        tk.Entry(root,textvariable=v,font=('Arial',14),relief='flat').place(x=x,y=130,width=95,height=34)
        return v
    title = label(24,12,'',19)
    stock = label(24,62,'')
    sku,qty,cash,ref = [field(*v) for v in [(26,'Item ID','A'),(140,'Quantity','1'),(418,'Cash in CNY',''),(535,'Sale ID','')]]
    paper = tk.Label(root,font=('Consolas',14),fg='#11364c',bg='white',anchor='nw',justify='left',padx=14,pady=12)
    paper.place(x=26,y=186,width=698,height=190)
    status = label(24,400,'',11)
    def action(op):
        try:
            key = ''
            if op == 'New sale':
                pos.start()
            elif op == 'Return':
                if not ref.get().strip():
                    raise ValueError('Enter a sale ID first')
                pos.start(ref.get().strip().upper())
            elif op == 'Add item':
                pos.enter(sku.get().strip().upper(),qty.get())
            else:
                key = pos.finish(cash.get())
                cash.set('')
                if key.startswith('S'):
                    ref.set(key)
            b = pos.basket
            r = pos.ledger.data['records'].get(key)
            lines,orig,total = (r['lines'],r['original'],r['total']) if r else (b.lines,b.original,b.total())
            title.config(text='MARKET    /    '+('Return for '+orig if orig else 'Cash sale')+('     Receipt '+key if key else ''))
            stock.config(text='      '.join(f'{s}   {n}   {money(p)}   ({pos.ledger.data["stock"][s]} left)' for s,(n,p) in pos.catalog.items()))
            rows = ['Item                 Qty       Unit       Amount']
            for s,(q,p) in lines.items():
                rows.append(f'{pos.catalog[s][0]:18}{q:6}{money(p):>11}{money(p*q):>13}')
            rows.append(('Refund' if orig else 'Total').ljust(35)+money(total).rjust(13))
            if r and not orig:
                rows.append('Cash   '+money(r['cash'])+'       Change   '+money(r['cash']-total))
            paper.config(text='\n'.join(rows))
            status.config(fg='#096b62',text='Saved. Ready for a new sale.' if key else 'Review the amount before confirming.')
        except (ValueError,OSError) as e:
            status.config(text=str(e)[:45],fg='#af3526')
    for x,y,t in [(257,130,'Add item'),(646,130,'Return'),(418,396,'New sale'),(554,396,'Confirm')]:
        tk.Button(root,text=t,command=lambda t=t:action(t),bg='#096b62',fg='white',font=('Segoe UI',11,'bold'),relief='flat').place(x=x,y=y,width=88 if x==646 else 120,height=35)
    action('New sale')
    if demo:
        from PIL import ImageGrab
        import time
        for i,(op,s,q) in enumerate([('Add item','A','2'),('Add item','B','1'),('Confirm','A','1'),('Return','A','1'),('Add item','A','1'),('Confirm','A','1'),('Return','A','2'),('Add item','A','2')]):
            sku.set(s)
            qty.set(q)
            if i==2: cash.set('20')
            action(op)
            root.update()
            time.sleep(.25)
            x,y=root.winfo_rootx(),root.winfo_rooty()
            ImageGrab.grab((x,y,x+750,y+470)).save(f'frame{i}.png')
        root.destroy()
    else:
        root.mainloop()
